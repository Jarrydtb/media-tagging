
import { Command } from '@tauri-apps/plugin-shell';

interface JsonRpcResponse {
    jsonrpc: '2.0';
    result?: unknown;
    error?: {
        code: number;
        message: string;
        traceback?: string;
    };
    id: number;
}

interface PendingRequest {
    resolve: (value: unknown) => void;
    reject: (error: Error) => void;
    timeout?: ReturnType<typeof setTimeout>;
}

interface ChildProcessHandle {
    pid: number;
    write(data: string): Promise<void>;
    kill(): Promise<void>;
}

class PythonSidecarClient {
    private sidecarProcess: ReturnType<typeof Command.sidecar> | null = null;
    private child: ChildProcessHandle | null = null;

    private requestId = 0;
    private pendingRequests = new Map<number, PendingRequest>();

    private initPromise: Promise<void> | null = null;

    private handleStdoutLine(line: string) {
        if (!line.trim()) return;

        try {
            const response: JsonRpcResponse = JSON.parse(line);

            const pending = this.pendingRequests.get(response.id);

            if (!pending) {
                console.warn('Received response for unknown request:', response.id);
                return;
            }

            this.pendingRequests.delete(response.id);

            if (pending.timeout) {
                clearTimeout(pending.timeout);
            }

            if (response.error) {
                const error = new Error(response.error.message);
                pending.reject(error);
            } else {
                pending.resolve(response.result);
            }
        } catch (error) {
            console.error('Failed to parse JSON-RPC response:', line, error);
        }
    }

    private rejectPendingRequests(error: Error) {
        for (const [id, pending] of this.pendingRequests) {
            if (pending.timeout) {
                clearTimeout(pending.timeout);
            }

            pending.reject(error);
            this.pendingRequests.delete(id);
        }
    }

    async init(): Promise<void> {
        // Already running
        if (this.child) return;

        // Prevent multiple simultaneous spawn attempts
        if (this.initPromise) {
            return this.initPromise;
        }

        const startup = (async () => {
            const command = Command.sidecar('python-sidecar');

            this.sidecarProcess = command;

            // Listen for stdout responses
            command.stdout.on('data', (line: string) => {
                console.log('[Python stdout]', line);
                this.handleStdoutLine(line);
            });

            // Keep stderr separate from stdout
            command.stderr.on('data', (line: string) => {
                console.error('[Python Sidecar]', line);
            });

            // Process termination
            command.on('close', (data) => {
                console.error(
                    `Sidecar closed: code=${data.code}, signal=${data.signal}`
                );

                this.child = null;
                this.sidecarProcess = null;

                this.rejectPendingRequests(
                    new Error('Python sidecar process terminated.')
                );
            });

            // Spawn/runtime errors
            command.on('error', (error) => {
                console.error('Sidecar process error:', error);

                this.child = null;
                this.sidecarProcess = null;

                this.rejectPendingRequests(
                    new Error(`Python sidecar error: ${error}`)
                );
            });

            const child = await command.spawn();

            this.child = child;

            console.log(
                'Python sidecar spawned successfully. PID:',
                child.pid
            );
        })();

        this.initPromise = startup;

        try {
            await startup;
        } finally {
            if (this.initPromise === startup) {
                this.initPromise = null;
            }
        }
    }

    async call(
        method: string,
        params: Record<string, unknown> = {},
        timeoutMs = 0
    ): Promise<unknown> {
        await this.init();

        const child = this.child;

        if (!child) {
            throw new Error('Python sidecar is not running.');
        }

        const id = ++this.requestId;

        const request = {
            jsonrpc: '2.0',
            method,
            params,
            id
        };

        return new Promise((resolve, reject) => {
            const pending: PendingRequest = {
                resolve,
                reject
            };

            // Optional request timeout (0 = no timeout)
            if (timeoutMs > 0) {
                pending.timeout = setTimeout(() => {
                    this.pendingRequests.delete(id);
                    reject(
                        new Error(`Request '${method}' timed out.`)
                    );
                }, timeoutMs);
            }

            this.pendingRequests.set(id, pending);

            // Send request to Python
            child.write(JSON.stringify(request) + '\n').catch((error) => {
                this.pendingRequests.delete(id);

                if (pending.timeout) {
                    clearTimeout(pending.timeout);
                }

                reject(
                    new Error(`Failed to write to Python sidecar: ${error}`)
                );
            });
        });
    }

    async dispose(): Promise<void> {
        const child = this.child;

        this.child = null;
        this.sidecarProcess = null;

        this.rejectPendingRequests(
            new Error('Python sidecar was shut down.')
        );

        if (child) {
            await child.kill();
        }
    }
}

export const sidecar = new PythonSidecarClient();
