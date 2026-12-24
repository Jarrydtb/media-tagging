import { Injectable } from '@angular/core';
import { Command, Child } from '@tauri-apps/plugin-shell';

interface JsonRpcResponse {
    jsonrpc: '2.0';
    result?: any;
    error?: {
        code: number;
        message: string;
        traceback?: string;
    };
    id: number;
}

@Injectable({
    providedIn: 'root'
})
export class SidecarService {
    private child: Child | null = null;
    private requestId = 0;
    private pendingRequests = new Map<number, { resolve: (val: any) => void; reject: (err: any) => void }>();
    private buffer = '';

    async init(): Promise<void> {

        const { appDataDir } = await import('@tauri-apps/api/path');



        if (this.child) return;

        const command = Command.sidecar('binaries/python-sidecar', [], {
            env: {
                APP_DATA_DIR: await appDataDir(),
            }
        });

        command.on('close', (data) => {
            console.log(`Python sidecar exited with code ${data.code}`);
            this.child = null;
            for (const [id, pending] of this.pendingRequests) {
                pending.reject(
                    new Error(`Python sidecar exited unexpectedly (code ${data.code})`)
                );
                this.pendingRequests.delete(id);
            }
        });

        command.on('error', (error) => {
            console.error(`Python sidecar error: ${error}`);
        });

        command.stdout.on('data', (chunk: string) => {
            this.handleStdoutLine(chunk);
        });

        command.stderr.on('data', (chunk: string) => {
            this.logToFile('[Python sidecar stderr]' + chunk);
        });

        this.child = await command.spawn();
        console.log('Python sidecar spawned with PID:', this.child.pid);
    }

    async shutdown(): Promise<void> {
        if (this.child) {
            console.log('Terminating Python sidecar...');
            await this.child.kill();
            this.child = null;
            this.pendingRequests.clear();
        }
    }

    private handleStdoutLine(chunk: string) {
        this.buffer += chunk;
        const lines = this.buffer.split('\n');
        this.buffer = lines.pop() || '';

        for (const line of lines) {
            if (!line.trim()) continue;
            try {
                const response: JsonRpcResponse = JSON.parse(line);
                const pending = this.pendingRequests.get(response.id);

                if (pending) {
                    this.pendingRequests.delete(response.id);
                    if (response.error) {
                        pending.reject(new Error(response.error.message));
                    } else {
                        pending.resolve(response.result);
                    }
                }
            } catch (e) {
                console.error('Failed to parse JSON-RPC response:', line, e);
            }
        }
    }

    async call<T>(method: string, params: Record<string, unknown> = {}): Promise<T> {
        if (!this.child) {
            await this.init();
        }

        const id = ++this.requestId;
        const request = { jsonrpc: '2.0', method, params, id };

        return new Promise((resolve, reject) => {
            this.pendingRequests.set(id, { resolve, reject });
            this.child!.write(JSON.stringify(request) + '\n');
        });
    }

    private async logToFile(message: string): Promise<void> {
        try {
            const { appDataDir,  } = await import('@tauri-apps/api/path');
            const { mkdir, writeFile } = await import('@tauri-apps/plugin-fs');

            const dir = await appDataDir();
            await mkdir(dir, { recursive: true });

            await writeFile(
                `${dir}/sidecar_debug.log`,
                new TextEncoder().encode(
                    `${new Date().toISOString()} ${message}\n`
                ),
                {append: true}
            );
        } catch (error) {
            console.error('Could not write diagnostic log:', error);
        }
    }
}