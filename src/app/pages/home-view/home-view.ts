import {Component, signal} from '@angular/core';
import {CommonModule} from '@angular/common';
import { open } from '@tauri-apps/plugin-dialog';
import { SidecarService } from '../../services/sidecar.service';
import {JobResults, ReviewResponse, ScanResult, InitTaskResponse, TaskResponse} from "../../sidecar.models";
import {Loader} from "../../components/loader/loader";
import {ReviewItem} from "../../components/review-item/review-item";
import {JobService} from "../../services/job.service";
import {ScanResults} from "../../components/scan-results/scan-results";

@Component({
  selector: 'app-home-view',
  standalone: true,
  imports: [CommonModule, ScanResults],
  templateUrl: './home-view.html',
  styleUrls: ['./home-view.css'],
})
export class HomeView {

  scanJobResult = signal<JobResults | null>(null);
  selectedPath = signal<string | null>(null);
  taskId = signal<string | null>(null);
  task = signal<TaskResponse<ScanResult> | null>(null);

  items = signal<ScanResult[]|null>(null);
  loadingReviews = signal<boolean>(false);
  isScanning = signal(false);
  error = signal<string | null>(null);

  constructor(
      private sidecar: SidecarService,
      private jobService: JobService,
  ) {
  }

  async ngOnInit() {
    console.log(this.jobService.get("jobId"))
    await this.getJobDetails();
  }

  async selectDirectory(): Promise<void> {
    const selected = await open({
      directory: true,
      multiple: false,
    });

    if (typeof selected === 'string') {
      this.selectedPath.set(selected);
    }
  }

  async startScan(): Promise<void> {
    if (!this.selectedPath() || this.isScanning()) {
      return;
    }

    this.error.set(null);
    this.task.set(null);
    this.taskId.set(null);
    this.isScanning.set(false);

    try {
      // Start the background task.
      const response = await this.sidecar.call<InitTaskResponse>(
          'scan.start',
          {
            paths: [this.selectedPath()],
          },
      );

      console.log(response);
      this.jobService.set("jobId", response.job_id  ?? null);
      this.taskId.set(response.task_id);

      // Poll until the task reaches a terminal state.
      await this.pollTask(this.taskId());
    } catch (error) {
      this.error.set(String(error));
    } finally {
      this.isScanning.set(false);
    }
  }

  private async pollTask(taskId: string|null): Promise<void> {
    if(taskId == null){
      return;
    }
    while (true) {
      const response = await this.sidecar.call<TaskResponse<ScanResult>>(
          'task.get',
          {
            task_id: taskId,
          },
      );
      this.task.set(response);

      if (
          response.status === 'completed' ||
          response.status === 'failed' ||
          response.status === 'cancelled'
      ) {
        break;
      }

      // Give the sidecar time to process before querying again.
      await new Promise(resolve => setTimeout(resolve, 100));
    }
    // Fetch review items
    await this.onScanCompleted();
  }

  async onScanCompleted(): Promise<void> {
    await this.getJobDetails();
  }

  async cancelScan(): Promise<void> {
    if (!this.taskId() || !this.isScanning()) {
      return;
    }

    try {
      await this.sidecar.call<{ cancelled: boolean }>(
          'task.cancel',
          {
            task_id: this.taskId(),
          },
      );
    } catch (error) {
      this.error.set(String(error));
    }
  }

  async getJobDetails(): Promise<void> {
    try {
      const jobId = this.jobService.get("jobId");
      if(jobId == null){
        return;
      }
      const response: JobResults = await this.sidecar.call<JobResults>("scan.fetch", {job_id: jobId});
      console.log(response);
      this.scanJobResult.set(response);
    } catch (e) {
      console.error(e);
    }
  }
}