export interface ReviewQueueItem {
    id: number;
    image: string | null;
    source_image_path: string;
    bbox: {
        x1: number;
        y1: number;
        x2: number;
        y2: number;
    };
    error?: string;
}

export interface ReviewQueueResponse {
    items: ReviewQueueItem[];
    total: number;
    limit: number;
    offset: number;
}

export interface ReviewActionResponse {
    success: boolean;
    id: number;
    name?: string;
}