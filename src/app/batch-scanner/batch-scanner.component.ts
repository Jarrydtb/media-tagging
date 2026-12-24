import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { open } from '@tauri-apps/plugin-dialog';
import { ScanResponse} from "../interfaces";
import { SidecarService } from '../services/sidecar.service';

@Component({
    selector: 'app-batch-scanner',
    standalone: true,
    imports: [CommonModule],
    template: `
        <div class="p-6">
            <h2 class="text-xl font-bold mb-4">
                Batch Face Recognition
            </h2>

            <button
                    (click)="selectFolderAndScan()"
                    [disabled]="isScanning"
                    class="bg-green-600 hover:bg-green-700 text-white font-medium px-4 py-2 rounded shadow transition"
            >
                {{ isScanning ? 'Scanning Directory...' : 'Select Photo Folder & Scan' }}
            </button>

            <div *ngIf="scanResult" class="mt-4 p-4 bg-gray-50 dark:bg-gray-800 rounded border">
                <h3 class="font-semibold text-lg">Scan Complete</h3>

                <p>Processed Images: {{ scanResult.data?.processed_count }}</p>
                <p>New Unknown Faces Queued: {{ scanResult.data?.unknown_queued_count }}</p>
            </div>

            <div *ngIf="errorMessage" class="mt-4 p-4 bg-red-100 rounded">
                {{ errorMessage }}
            </div>
        </div>
    `
})
export class BatchScannerComponent {
    isScanning = false;

    scanResult: ScanResponse | null = null;
    errorMessage: string | null = null;

    constructor(private sidecar: SidecarService) {}

    async selectFolderAndScan(): Promise<void> {
        try {
            const selectedPath = await open({
                directory: true,
                multiple: false,
                title: 'Select Folder Containing Photos'
            });

            if (!selectedPath || typeof selectedPath !== 'string') {
                return;
            }

            this.isScanning = true;
            this.scanResult = null;
            this.errorMessage = null;

            const result = await this.sidecar.call<ScanResponse>(
                'scan_directory',
                { directory_path: selectedPath }
            );

            if (result.status === 'ERROR') {
                this.errorMessage = result.error?.message ?? 'Scanning failed.';
                return;
            }

            this.scanResult = result;

        } catch (err) {
            console.error('Error during batch scanning:', err);
            this.errorMessage = 'An unexpected error occurred during scanning.';
        } finally {
            this.isScanning = false;
        }
    }
}