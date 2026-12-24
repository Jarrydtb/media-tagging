export interface InitTaskResponse {
    task_id: string;
    job_id: string|null;
}

export type TaskStatus =
    | 'pending'
    | 'running'
    | 'completed'
    | 'failed'
    | 'cancelled';

export interface TaskResponse<T> {
    id: string;
    status: TaskStatus;
    progress: number;
    total: number;
    message: string | null;
    result: T[] | null;
    error: string | null;
}

export interface ScanResult {
    review_id: number;
    image_path: string;
    bbox: number[];
    match: PersonMatch|null;
    base64_thumbnail: string|null|unknown;
}

export interface PersonMatch {
    person_id: string;
    name: string;
    display_name: string;
    similarity: number;
}

export interface ReviewResponse{
    items: ScanResult[];
}

export interface JobResults {
    job_id: string;
    found: boolean;
    input_path: string;
    input_thumbnail: string;
    media_count: number;
    face_count: number;
    known_count: number;
    unknown_count: number;
    detections: ScanResult[];
}
