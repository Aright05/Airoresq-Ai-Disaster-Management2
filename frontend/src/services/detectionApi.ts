import axios, { AxiosError } from 'axios';
import type {
  FrameDetectionResponse,
  HealthResponse,
  ImageDetectionResponse,
  VideoDetectionResponse,
} from '../types/detection';

export const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/+$/, '') ||
  'http://127.0.0.1:8000';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 180000,
});

function extractApiError(error: unknown, fallbackMessage: string): Error {
  if (axios.isAxiosError(error)) {
    const axiosErr = error as AxiosError<{ detail?: string }>;
    if (!axiosErr.response) {
      return new Error(
        `Cannot reach AeroResQ AI backend at ${API_BASE_URL}. Please ensure the FastAPI server is running.`,
      );
    }
    const detail = axiosErr.response.data?.detail;
    if (typeof detail === 'string' && detail.trim().length > 0) {
      return new Error(detail);
    }
    return new Error(`Server error (${axiosErr.response.status}): ${fallbackMessage}`);
  }
  if (error instanceof Error) {
    return error;
  }
  return new Error(fallbackMessage);
}

export function buildOutputUrl(relativePath: string, download = false): string {
  const cleanPath = relativePath.startsWith('/') ? relativePath : `/${relativePath}`;
  const base = `${API_BASE_URL}${cleanPath}`;
  return download ? `${base}?download=true` : base;
}

export async function checkHealth(): Promise<HealthResponse> {
  try {
    const { data } = await apiClient.get<HealthResponse>('/api/health', {
      timeout: 5000,
    });
    if (!data || typeof data.status !== 'string') {
      throw new Error('Invalid health response from backend.');
    }
    return data;
  } catch (err) {
    throw extractApiError(err, 'Failed to check backend health.');
  }
}

export async function detectImage(file: File): Promise<ImageDetectionResponse> {
  const formData = new FormData();
  formData.append('file', file);

  try {
    const { data } = await apiClient.post<ImageDetectionResponse>(
      '/api/detect/image',
      formData,
      {
        headers: { 'Content-Type': 'multipart/form-data' },
      },
    );
    if (!data || !Array.isArray(data.detections) || !data.annotated_image_url) {
      throw new Error('Unexpected image detection response format.');
    }
    return data;
  } catch (err) {
    throw extractApiError(err, 'Image human detection failed.');
  }
}

export async function detectVideo(file: File): Promise<VideoDetectionResponse> {
  const formData = new FormData();
  formData.append('file', file);

  try {
    const { data } = await apiClient.post<VideoDetectionResponse>(
      '/api/detect/video',
      formData,
      {
        headers: { 'Content-Type': 'multipart/form-data' },
      },
    );
    if (!data || !Array.isArray(data.frame_results) || !data.annotated_video_url) {
      throw new Error('Unexpected video detection response format.');
    }
    return data;
  } catch (err) {
    throw extractApiError(err, 'Video human detection failed.');
  }
}

export async function detectFrame(
  frameBlob: Blob,
  signal?: AbortSignal,
): Promise<FrameDetectionResponse> {
  const formData = new FormData();
  formData.append('file', frameBlob, 'webcam_frame.jpg');

  try {
    const { data } = await apiClient.post<FrameDetectionResponse>(
      '/api/detect/frame',
      formData,
      {
        headers: { 'Content-Type': 'multipart/form-data' },
        signal,
        timeout: 15000,
      },
    );
    if (!data || !Array.isArray(data.detections)) {
      throw new Error('Unexpected frame detection response format.');
    }
    return data;
  } catch (err) {
    if (axios.isCancel(err)) {
      throw err;
    }
    throw extractApiError(err, 'Live frame human detection failed.');
  }
}
