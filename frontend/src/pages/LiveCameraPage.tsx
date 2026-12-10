import axios from 'axios';
import {
  Activity,
  Clock,
  Cpu,
  Download,
  FileJson,
  Film,
  Users,
} from 'lucide-react';
import { useCallback, useEffect, useRef, useState } from 'react';
import { CameraPreview, type CameraStatus } from '../components/CameraPreview';
import { ConfidenceList } from '../components/ConfidenceList';
import { DetectionSummary } from '../components/DetectionSummary';
import { ErrorMessage } from '../components/ErrorMessage';
import { FrameStatistics } from '../components/FrameStatistics';
import { ImagePreview } from '../components/ImagePreview';
import { LoadingIndicator } from '../components/LoadingIndicator';
import { VideoPlayer } from '../components/VideoPlayer';
import { useSession } from '../context/SessionContext';
import { buildOutputUrl, detectFrame, detectImage, detectVideo } from '../services/detectionApi';
import type {
  DetectionItem,
  ImageDetectionResponse,
  VideoDetectionResponse,
} from '../types/detection';

const MAX_RECORDING_SECONDS = 120;
const MAX_VIDEO_BYTES = 100 * 1024 * 1024;
const LIVE_CAPTURE_MAX_WIDTH = 640;
const PREFERRED_MIME_TYPES = [
  'video/webm;codecs=vp9',
  'video/webm;codecs=vp8',
  'video/webm',
  'video/mp4',
];

function selectSupportedMimeType(): string | undefined {
  if (typeof MediaRecorder === 'undefined' || typeof MediaRecorder.isTypeSupported !== 'function') {
    return undefined;
  }
  return PREFERRED_MIME_TYPES.find((mime) => MediaRecorder.isTypeSupported(mime));
}

function mapCameraError(err: unknown): string {
  if (err instanceof DOMException) {
    switch (err.name) {
      case 'NotAllowedError':
        return 'Camera permission was denied. Please allow camera access in your browser site settings and try again.';
      case 'NotFoundError':
        return 'No camera device was found on this system. Connect a webcam and try again.';
      case 'NotReadableError':
        return 'The camera is currently in use by another application or could not be read by the operating system.';
      case 'OverconstrainedError':
        return 'The requested camera constraints could not be satisfied by your hardware.';
      case 'SecurityError':
        return 'Camera access requires a secure browser context (HTTPS or localhost).';
      default:
        return err.message || 'Unable to access the laptop camera.';
    }
  }
  if (err instanceof Error) {
    return err.message;
  }
  return 'An unexpected error occurred while accessing the camera.';
}

function drawLiveOverlay(
  canvas: HTMLCanvasElement,
  video: HTMLVideoElement,
  detections: DetectionItem[],
  frameWidth: number,
  frameHeight: number,
) {
  const displayWidth = video.clientWidth;
  const displayHeight = video.clientHeight;
  if (displayWidth === 0 || displayHeight === 0) return;

  if (canvas.width !== displayWidth || canvas.height !== displayHeight) {
    canvas.width = displayWidth;
    canvas.height = displayHeight;
  }

  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  ctx.clearRect(0, 0, displayWidth, displayHeight);

  const videoAspect = video.videoWidth / (video.videoHeight || 1);
  const containerAspect = displayWidth / displayHeight;

  let renderW = displayWidth;
  let renderH = displayHeight;
  let offsetX = 0;
  let offsetY = 0;

  if (videoAspect > containerAspect) {
    renderH = displayWidth / videoAspect;
    offsetY = (displayHeight - renderH) / 2;
  } else {
    renderW = displayHeight * videoAspect;
    offsetX = (displayWidth - renderW) / 2;
  }

  const scaleX = renderW / (frameWidth || 1);
  const scaleY = renderH / (frameHeight || 1);

  ctx.lineWidth = 2.5;
  ctx.font = '600 12px Inter, system-ui, sans-serif';

  for (const det of detections) {
    const [bx1, by1, bx2, by2] = det.bbox_xyxy;
    const x = offsetX + bx1 * scaleX;
    const y = offsetY + by1 * scaleY;
    const w = (bx2 - bx1) * scaleX;
    const h = (by2 - by1) * scaleY;

    ctx.strokeStyle = '#00BFA6';
    ctx.strokeRect(x, y, w, h);

    const label = `person ${(det.confidence * 100).toFixed(0)}%`;
    const textW = ctx.measureText(label).width;
    const labelH = 20;
    const labelY = Math.max(0, y - labelH);

    ctx.fillStyle = '#00BFA6';
    ctx.fillRect(x, labelY, textW + 10, labelH);

    ctx.fillStyle = '#123B46';
    ctx.fillText(label, x + 5, labelY + 14);
  }
}

export function LiveCameraPage() {
  const { recordActivity, health } = useSession();

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const overlayCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const offscreenCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);
  const timerRef = useRef<number | null>(null);
  const isMountedRef = useRef(true);
  const discardOnUnmountRef = useRef(false);

  const isDetectingRef = useRef(false);
  const inFlightRef = useRef(false);
  const abortControllerRef = useRef<AbortController | null>(null);

  const [status, setStatus] = useState<CameraStatus>('Idle');
  const [error, setError] = useState<string | null>(null);

  const [isDetecting, setIsDetecting] = useState(false);
  const [liveHumanCount, setLiveHumanCount] = useState<number | null>(null);

  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [processingMode, setProcessingMode] = useState<'image' | 'video' | null>(null);

  const [capturedPhotoUrl, setCapturedPhotoUrl] = useState<string | null>(null);
  const [imageResult, setImageResult] = useState<ImageDetectionResponse | null>(null);

  const [recordedVideoUrl, setRecordedVideoUrl] = useState<string | null>(null);
  const [videoResult, setVideoResult] = useState<VideoDetectionResponse | null>(null);

  useEffect(() => {
    return () => {
      if (capturedPhotoUrl) URL.revokeObjectURL(capturedPhotoUrl);
    };
  }, [capturedPhotoUrl]);

  useEffect(() => {
    return () => {
      if (recordedVideoUrl) URL.revokeObjectURL(recordedVideoUrl);
    };
  }, [recordedVideoUrl]);

  const clearOverlayCanvas = useCallback(() => {
    const canvas = overlayCanvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (ctx) {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
    }
  }, []);

  const stopLiveDetection = useCallback(() => {
    isDetectingRef.current = false;
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    inFlightRef.current = false;
    clearOverlayCanvas();
    if (isMountedRef.current) {
      setIsDetecting(false);
      setLiveHumanCount(null);
    }
  }, [clearOverlayCanvas]);

  const clearRecordingTimer = useCallback(() => {
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  const stopStream = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  const stopRecorderIfActive = useCallback(
    (discardResult: boolean) => {
      clearRecordingTimer();
      const recorder = recorderRef.current;
      if (recorder && recorder.state !== 'inactive') {
        discardOnUnmountRef.current = discardResult;
        recorder.stop();
      }
      if (isMountedRef.current) {
        setIsRecording(false);
      }
    },
    [clearRecordingTimer],
  );

  const handleStopCamera = useCallback(() => {
    stopLiveDetection();
    stopRecorderIfActive(false);
    stopStream();
    setStatus('Idle');
  }, [stopLiveDetection, stopRecorderIfActive, stopStream]);

  const handleStartCamera = useCallback(async () => {
    if (status === 'Starting' || status === 'Active' || streamRef.current) {
      return;
    }

    if (
      typeof window === 'undefined' ||
      !window.isSecureContext ||
      !navigator.mediaDevices?.getUserMedia
    ) {
      setStatus('Error');
      setError(
        'Camera preview is unsupported or blocked in this browser context. Open AeroResQ AI over HTTPS or http://localhost / http://127.0.0.1.',
      );
      return;
    }

    setError(null);
    setStatus('Starting');

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: true,
        audio: false,
      });

      if (!isMountedRef.current) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }

      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
      setStatus('Active');
    } catch (err) {
      stopStream();
      setStatus('Error');
      setError(mapCameraError(err));
    }
  }, [status, stopStream]);

  const runSequentialDetectionLoop = useCallback(async () => {
    while (isDetectingRef.current && isMountedRef.current) {
      if (inFlightRef.current) {
        await new Promise((r) => window.setTimeout(r, 30));
        continue;
      }

      const videoEl = videoRef.current;
      if (!videoEl || videoEl.videoWidth === 0 || videoEl.videoHeight === 0) {
        await new Promise((r) => window.setTimeout(r, 50));
        continue;
      }

      const scale = Math.min(1, LIVE_CAPTURE_MAX_WIDTH / videoEl.videoWidth);
      const targetW = Math.max(1, Math.round(videoEl.videoWidth * scale));
      const targetH = Math.max(1, Math.round(videoEl.videoHeight * scale));

      if (!offscreenCanvasRef.current) {
        offscreenCanvasRef.current = document.createElement('canvas');
      }
      const captureCanvas = offscreenCanvasRef.current;
      captureCanvas.width = targetW;
      captureCanvas.height = targetH;

      const ctx = captureCanvas.getContext('2d');
      if (!ctx) {
        setError('Unable to initialize canvas for live frame capture.');
        stopLiveDetection();
        break;
      }
      ctx.drawImage(videoEl, 0, 0, targetW, targetH);

      const blob = await new Promise<Blob | null>((resolve) =>
        captureCanvas.toBlob(resolve, 'image/jpeg', 0.75),
      );
      if (!blob || !isDetectingRef.current || !isMountedRef.current) {
        break;
      }

      inFlightRef.current = true;
      const controller = new AbortController();
      abortControllerRef.current = controller;

      try {
        const res = await detectFrame(blob, controller.signal);
        if (!isDetectingRef.current || !isMountedRef.current) break;

        setLiveHumanCount(res.human_count);
        if (overlayCanvasRef.current && videoRef.current) {
          drawLiveOverlay(
            overlayCanvasRef.current,
            videoRef.current,
            res.detections,
            res.frame_width,
            res.frame_height,
          );
        }
      } catch (err) {
        if (axios.isCancel(err)) {
          break;
        }
        if (isMountedRef.current) {
          setError(err instanceof Error ? err.message : 'Live detection request failed.');
        }
        stopLiveDetection();
        break;
      } finally {
        inFlightRef.current = false;
        abortControllerRef.current = null;
      }
    }
  }, [stopLiveDetection]);

  const handleStartDetection = useCallback(() => {
    if (status !== 'Active' || isRecording || processingMode !== null || isDetectingRef.current) {
      return;
    }
    setError(null);
    isDetectingRef.current = true;
    setIsDetecting(true);
    setLiveHumanCount(0);
    void runSequentialDetectionLoop();
  }, [status, isRecording, processingMode, runSequentialDetectionLoop]);

  const handleCapturePhoto = useCallback(async () => {
    if (status !== 'Active' || isRecording || processingMode !== null || isDetecting) return;
    const videoEl = videoRef.current;
    if (!videoEl || videoEl.videoWidth === 0 || videoEl.videoHeight === 0) {
      setError('Camera frame is not ready yet. Wait a moment and try again.');
      return;
    }

    const canvas = document.createElement('canvas');
    canvas.width = videoEl.videoWidth;
    canvas.height = videoEl.videoHeight;
    const ctx = canvas.getContext('2d');
    if (!ctx) {
      setError('Unable to initialize canvas context for photo capture.');
      return;
    }
    ctx.drawImage(videoEl, 0, 0, canvas.width, canvas.height);

    const blob = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob(resolve, 'image/jpeg', 0.92),
    );
    if (!blob || blob.size === 0) {
      setError('Failed to encode captured frame as JPEG.');
      return;
    }

    const file = new File([blob], 'webcam_capture.jpg', { type: 'image/jpeg' });
    setCapturedPhotoUrl(URL.createObjectURL(file));
    setImageResult(null);
    setVideoResult(null);
    setRecordedVideoUrl(null);
    setError(null);
    setProcessingMode('image');

    try {
      const data = await detectImage(file);
      if (!isMountedRef.current) return;
      setImageResult(data);
      recordActivity({
        mediaType: 'image',
        filename: data.filename,
        humansCount: data.total_humans,
        processingTimeSeconds: data.processing_time_seconds,
      });
    } catch (err) {
      if (!isMountedRef.current) return;
      setError(err instanceof Error ? err.message : 'Photo detection failed.');
    } finally {
      if (isMountedRef.current) {
        setProcessingMode(null);
      }
    }
  }, [status, isRecording, processingMode, isDetecting, recordActivity]);

  const handleStopRecording = useCallback(() => {
    stopRecorderIfActive(false);
  }, [stopRecorderIfActive]);

  const handleStartRecording = useCallback(() => {
    if (
      status !== 'Active' ||
      !streamRef.current ||
      isRecording ||
      processingMode !== null ||
      isDetecting
    ) {
      return;
    }

    if (typeof MediaRecorder === 'undefined') {
      setError('Video recording is not supported in this browser (MediaRecorder unavailable).');
      return;
    }

    setError(null);
    setImageResult(null);
    setCapturedPhotoUrl(null);
    setVideoResult(null);
    setRecordedVideoUrl(null);
    chunksRef.current = [];
    discardOnUnmountRef.current = false;

    const mimeType = selectSupportedMimeType();
    let recorder: MediaRecorder;
    try {
      recorder = mimeType
        ? new MediaRecorder(streamRef.current, { mimeType })
        : new MediaRecorder(streamRef.current);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to initialize video recorder.');
      return;
    }

    recorder.ondataavailable = (event: BlobEvent) => {
      if (event.data && event.data.size > 0) {
        chunksRef.current.push(event.data);
      }
    };

    recorder.onerror = () => {
      clearRecordingTimer();
      if (isMountedRef.current) {
        setIsRecording(false);
        setError('An error occurred while recording video from the webcam.');
      }
    };

    recorder.onstop = () => {
      clearRecordingTimer();
      recorderRef.current = null;
      if (discardOnUnmountRef.current || !isMountedRef.current) {
        chunksRef.current = [];
        return;
      }

      setIsRecording(false);
      const recordedType = recorder.mimeType || mimeType || 'video/webm';
      const blob = new Blob(chunksRef.current, { type: recordedType });
      chunksRef.current = [];

      if (blob.size === 0) {
        setError('Recorded video is empty. Try recording for at least 1 second.');
        return;
      }
      if (blob.size > MAX_VIDEO_BYTES) {
        setError(
          `Recorded video (${(blob.size / (1024 * 1024)).toFixed(1)} MB) exceeds the 100 MB upload limit.`,
        );
        return;
      }

      const ext = recordedType.includes('mp4') ? '.mp4' : '.webm';
      const file = new File([blob], `webcam_recording${ext}`, { type: recordedType });
      setRecordedVideoUrl(URL.createObjectURL(file));
      setProcessingMode('video');

      void detectVideo(file)
        .then((data) => {
          if (!isMountedRef.current) return;
          setVideoResult(data);
          recordActivity({
            mediaType: 'video',
            filename: data.filename,
            humansCount: data.total_detections,
            processingTimeSeconds: data.processing_time_seconds,
          });
        })
        .catch((err: unknown) => {
          if (!isMountedRef.current) return;
          setError(err instanceof Error ? err.message : 'Recorded video detection failed.');
        })
        .finally(() => {
          if (isMountedRef.current) {
            setProcessingMode(null);
          }
        });
    };

    recorderRef.current = recorder;
    setRecordingSeconds(0);
    setIsRecording(true);
    recorder.start(500);

    timerRef.current = window.setInterval(() => {
      setRecordingSeconds((prev) => {
        const next = prev + 1;
        if (next >= MAX_RECORDING_SECONDS) {
          stopRecorderIfActive(false);
          return MAX_RECORDING_SECONDS;
        }
        return next;
      });
    }, 1000);
  }, [
    status,
    isRecording,
    processingMode,
    isDetecting,
    clearRecordingTimer,
    recordActivity,
    stopRecorderIfActive,
  ]);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
      stopLiveDetection();
      stopRecorderIfActive(true);
      stopStream();
    };
  }, [stopLiveDetection, stopRecorderIfActive, stopStream]);

  return (
    <div className="space-y-6">
      {error && (
        <ErrorMessage
          title="Live Camera Error"
          message={error}
          onDismiss={() => {
            setError(null);
            if (status === 'Error') setStatus('Idle');
          }}
        />
      )}

      <CameraPreview
        videoRef={videoRef}
        overlayCanvasRef={overlayCanvasRef}
        status={status}
        isRecording={isRecording}
        recordingSeconds={recordingSeconds}
        maxRecordingSeconds={MAX_RECORDING_SECONDS}
        isProcessing={processingMode !== null}
        isDetecting={isDetecting}
        liveHumanCount={liveHumanCount}
        onStart={() => void handleStartCamera()}
        onStop={handleStopCamera}
        onCapturePhoto={() => void handleCapturePhoto()}
        onStartRecording={handleStartRecording}
        onStopRecording={handleStopRecording}
        onStartDetection={handleStartDetection}
        onStopDetection={stopLiveDetection}
      />

      {processingMode === 'image' && (
        <LoadingIndicator
          label="Running YOLO11n detection on captured photo..."
          sublabel="Sending webcam_capture.jpg to the FastAPI detection engine."
        />
      )}

      {processingMode === 'video' && (
        <LoadingIndicator
          label="Processing recorded webcam video frame by frame..."
          sublabel="Running YOLO11n inference and encoding annotated H.264 MP4 output."
        />
      )}

      {imageResult && (
        <>
          <DetectionSummary
            stats={[
              {
                label: 'Total Humans Detected',
                value: imageResult.total_humans,
                sublabel: imageResult.filename,
                icon: <Users className="h-4 w-4" />,
                accent: 'mint',
              },
              {
                label: 'Processing Time',
                value: `${imageResult.processing_time_seconds.toFixed(2)}s`,
                sublabel: 'End-to-end API inference',
                icon: <Clock className="h-4 w-4" />,
                accent: 'cyan',
              },
              {
                label: 'Model & Device',
                value: health?.model_name ?? 'yolo11n.pt',
                sublabel: health ? health.device : 'Backend inference',
                icon: <Cpu className="h-4 w-4" />,
                accent: 'teal',
              },
            ]}
          />

          <div className="flex flex-wrap items-center gap-3">
            <a
              href={buildOutputUrl(imageResult.annotated_image_url, true)}
              download
              className="inline-flex items-center gap-2 rounded-xl bg-[#00BFA6] px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition-colors hover:bg-[#00A892]"
            >
              <Download className="h-4 w-4" />
              <span>Download Annotated Image</span>
            </a>
            <a
              href={buildOutputUrl(imageResult.metadata_url, true)}
              download
              className="inline-flex items-center gap-2 rounded-xl border border-[#E2EBE8] bg-white px-4 py-2.5 text-sm font-semibold text-[#123B46] transition-colors hover:border-[#35B8E8]/50 hover:bg-[#F4F8F7]"
            >
              <FileJson className="h-4 w-4 text-[#35B8E8]" />
              <span>Download JSON Metadata</span>
            </a>
          </div>
        </>
      )}

      {(capturedPhotoUrl || imageResult) && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          {capturedPhotoUrl && (
            <ImagePreview
              title="Captured Webcam Photo"
              src={capturedPhotoUrl}
              alt="Captured webcam photo"
              badge="Capture"
            />
          )}
          {imageResult && (
            <ImagePreview
              title="Annotated Detection Output"
              src={buildOutputUrl(imageResult.annotated_image_url)}
              alt={`Annotated ${imageResult.filename}`}
              badge={`${imageResult.total_humans} detected`}
            />
          )}
        </div>
      )}

      {imageResult && (
        <ConfidenceList
          detections={imageResult.detections}
          title="Detected Humans & Bounding Boxes"
        />
      )}

      {videoResult && (
        <>
          <DetectionSummary
            stats={[
              {
                label: 'Total Frames',
                value: videoResult.total_frames,
                sublabel: `${videoResult.processing_time_seconds.toFixed(2)}s processing`,
                icon: <Film className="h-4 w-4" />,
                accent: 'teal',
              },
              {
                label: 'Total Detections',
                value: videoResult.total_detections,
                sublabel: 'Sum across all frames (no tracking IDs)',
                icon: <Users className="h-4 w-4" />,
                accent: 'mint',
              },
              {
                label: 'Max Humans / Frame',
                value: videoResult.max_humans_per_frame,
                sublabel: 'Peak single-frame count',
                icon: <Activity className="h-4 w-4" />,
                accent: 'cyan',
              },
              {
                label: 'Average / Frame',
                value: videoResult.average_humans_per_frame.toFixed(2),
                sublabel: 'Mean detections per frame',
                icon: <Clock className="h-4 w-4" />,
                accent: 'amber',
              },
            ]}
          />

          <div className="flex flex-wrap items-center gap-3">
            <a
              href={buildOutputUrl(videoResult.annotated_video_url, true)}
              download
              className="inline-flex items-center gap-2 rounded-xl bg-[#00BFA6] px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition-colors hover:bg-[#00A892]"
            >
              <Download className="h-4 w-4" />
              <span>Download Annotated Video</span>
            </a>
            <a
              href={buildOutputUrl(videoResult.metadata_url, true)}
              download
              className="inline-flex items-center gap-2 rounded-xl border border-[#E2EBE8] bg-white px-4 py-2.5 text-sm font-semibold text-[#123B46] transition-colors hover:border-[#35B8E8]/50 hover:bg-[#F4F8F7]"
            >
              <FileJson className="h-4 w-4 text-[#35B8E8]" />
              <span>Download JSON Metadata</span>
            </a>
          </div>
        </>
      )}

      {(recordedVideoUrl || videoResult) && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          {recordedVideoUrl && (
            <VideoPlayer
              title="Recorded Webcam Video"
              src={recordedVideoUrl}
              badge="Recording"
            />
          )}
          {videoResult && (
            <VideoPlayer
              title="Annotated Detection Video"
              src={buildOutputUrl(videoResult.annotated_video_url)}
              badge={`${videoResult.total_frames} frames`}
            />
          )}
        </div>
      )}

      {videoResult && <FrameStatistics frames={videoResult.frame_results} />}
    </div>
  );
}
