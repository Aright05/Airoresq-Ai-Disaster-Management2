export interface HealthResponse {
  status: string;
  python_version: string;
  model_status: string;
  model_name: string;
  device: string;
  cuda_available: boolean;
  gpu_name: string | null;
}

export interface DetectionItem {
  class_name: string;
  confidence: number;
  bbox_xyxy: [number, number, number, number];
}

export interface ImageDetectionResponse {
  status: string;
  filename: string;
  total_humans: number;
  detections: DetectionItem[];
  annotated_image_url: string;
  metadata_url: string;
  processing_time_seconds: number;
}

export interface FrameResult {
  frame_number: number;
  timestamp_seconds: number;
  human_count: number;
  detections: DetectionItem[];
}

export interface VideoDetectionResponse {
  status: string;
  filename: string;
  total_frames: number;
  total_detections: number;
  max_humans_per_frame: number;
  average_humans_per_frame: number;
  frame_results: FrameResult[];
  annotated_video_url: string;
  metadata_url: string;
  processing_time_seconds: number;
}

export interface SessionActivityItem {
  id: string;
  mediaType: 'image' | 'video';
  filename: string;
  humansCount: number;
  processingTimeSeconds: number;
  timestampIso: string;
}

export interface FrameDetectionResponse {
  status: string;
  frame_width: number;
  frame_height: number;
  human_count: number;
  detections: DetectionItem[];
  inference_time_ms: number;
}
