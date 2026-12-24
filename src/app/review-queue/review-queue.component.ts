import {ChangeDetectorRef, Component, OnInit, signal} from '@angular/core';
import { SidecarService } from '../services/sidecar.service';

import {
    ReviewQueueItem,
    ReviewQueueResponse,
} from './review-queue.models';
import {NgForOf, NgOptimizedImage} from "@angular/common";
import {InitTaskResponse, JobResults, ReviewResponse, ScanResult, TaskResponse} from "../sidecar.models";
import {Loader} from "../components/loader/loader";
import {ReviewItem} from "../components/review-item/review-item";

@Component({
    selector: 'app-review-queue',
    templateUrl: './review-queue.component.html',
    styleUrl: './review-queue.component.css',

    imports: [
        Loader,
        ReviewItem
    ]
})
export class ReviewQueueComponent implements OnInit {

    loadingReviews = signal<boolean>(false);
    items = signal<ScanResult[]|null>(null);
    taskId = signal<string|null>(null);

    total = 0;

    error: string | null = null;

    constructor(
        private sidecar: SidecarService,
    ) {}

    countUnknown(){
        if(this.loadingReviews()){
            return null;
        }
        const _items = this.items()
        if(_items == null){
            return null;
        }
        let count = 0;
        for(const item of _items){
            if(item.match == null){
                count++;
            }
        }
        return count;
    }

    async ngOnInit() {
        await this.loadReviews();
    }

    async rescanQueue(): Promise<void> {
        try {
            console.log("Rescanning queue");
            this.loadingReviews.set(true)
            const result = await this.sidecar.call<InitTaskResponse>(
                'queue.rescan', {}
            );
            if(result != null && result.task_id != null){
                this.taskId.set(result.task_id);
                // Poll until the task reaches a terminal state.
                await this.pollTask(this.taskId());
            }
        } catch (e) {
            console.error(e);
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
        await this.loadReviews();
    }

    async loadReviews(): Promise<void> {
        this.loadingReviews.set(true);
        try {
            const response = await this.sidecar.call<ReviewResponse>(
                'queue.fetch', {offset: 0, limit: 200}
            );
            console.log(response);
            this.items.set(response.items);
        } catch (error) {
            console.error("Failed to load reviews", error);
        } finally {
            this.loadingReviews.set(false)
        }
    }

    async onPersonCreation(): Promise<void> {
        await this.loadReviews();
    }
}