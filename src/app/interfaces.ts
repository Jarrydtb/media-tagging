export interface BaseResponse<T> {
    data: T | null;
    timestamp: string;
    status: 'SUCCESS' | 'ERROR';
    error: ErrorResponse | null;
}

export interface ErrorResponse {
    code: string;
    message: string;
}

export interface ScanResult {
    processed_count: number;
    unknown_queued_count: number;
}

export type ScanResponse = BaseResponse<ScanResult>;