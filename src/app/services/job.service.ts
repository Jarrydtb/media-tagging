import { Injectable } from "@angular/core";

declare global {
    interface Window {
        __jobInstances?: number;
    }
}

@Injectable({
    providedIn: "root",
})
export class JobService {
    readonly instanceId: number | undefined;
    private readonly globalState = new Map<string, unknown>();

    constructor() {
        window.__jobInstances = (window.__jobInstances ?? 0) + 1;
        this.instanceId = window.__jobInstances;
        console.log('[JobService] created #' + this.instanceId);
    }

    set<T>(key: string, value: T): void {
        console.log(`[JobService #${this.instanceId}] set`, key, value);
        this.globalState.set(key, value);
    }

    get<T>(key: string): T | null {
        const val = this.globalState.has(key) ? (this.globalState.get(key) as T) : null;
        console.log(`[JobService #${this.instanceId}] get`, key, '->', val);
        return val;
    }
}