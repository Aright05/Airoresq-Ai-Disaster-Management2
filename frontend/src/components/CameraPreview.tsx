import { Camera, CircleDot, ScanSearch, Square, Users, Video, VideoOff } from 'lucide-react';
import type { RefObject } from 'react';
import { EmptyState } from './EmptyState';

export type CameraStatus = 'Idle' | 'Starting' | 'Active' | 'Error';

interface CameraPreviewProps {
  videoRef: RefObject<HTMLVideoElement | null>;
  overlayCanvasRef: RefObject<HTMLCanvasElement | null>;
  status: CameraStatus;
  isRecording: boolean;
  recordingSeconds: number;
  maxRecordingSeconds: number;
  isProcessing: boolean;
  isDetecting: boolean;
  liveHumanCount: number | null;
  onStart: () => void;
  onStop: () => void;
  onCapturePhoto: () => void;
  onStartRecording: () => void;
  onStopRecording: () => void;
  onStartDetection: () => void;
  onStopDetection: () => void;
}

const STATUS_BADGE_STYLES: Record<CameraStatus, string> = {
  Idle: 'border-[#E2EBE8] bg-[#F4F8F7] text-[#647780]',
  Starting: 'border-[#35B8E8]/40 bg-[#35B8E8]/12 text-[#123B46]',
  Active: 'border-[#00BFA6]/40 bg-[#00BFA6]/12 text-[#123B46]',
  Error: 'border-[#F4A340]/45 bg-[#F4A340]/15 text-[#8A540D]',
};

const STATUS_DOT_STYLES: Record<CameraStatus, string> = {
  Idle: 'bg-[#647780]',
  Starting: 'bg-[#35B8E8] animate-pulse',
  Active: 'bg-[#00BFA6]',
  Error: 'bg-[#F4A340]',
};

function formatDuration(totalSeconds: number): string {
  const mins = Math.floor(totalSeconds / 60);
  const secs = totalSeconds % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

export function CameraPreview({
  videoRef,
  overlayCanvasRef,
  status,
  isRecording,
  recordingSeconds,
  maxRecordingSeconds,
  isProcessing,
  isDetecting,
  liveHumanCount,
  onStart,
  onStop,
  onCapturePhoto,
  onStartRecording,
  onStopRecording,
  onStartDetection,
  onStopDetection,
}: CameraPreviewProps) {
  const isActive = status === 'Active';
  const isStarting = status === 'Starting';

  return (
    <div className="overflow-hidden rounded-2xl border border-[#E2EBE8] bg-white shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E2EBE8] bg-[#F4F8F7] px-5 py-3.5">
        <div className="flex flex-wrap items-center gap-2.5">
          <Camera className="h-4 w-4 text-[#123B46]" />
          <span className="text-xs font-semibold uppercase tracking-wider text-[#123B46]">
            Laptop Webcam Feed
          </span>
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${STATUS_BADGE_STYLES[status]}`}
          >
            <span className={`h-1.5 w-1.5 rounded-full ${STATUS_DOT_STYLES[status]}`} />
            <span>{status}</span>
          </span>

          {isDetecting && (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#00BFA6]/45 bg-[#00BFA6]/15 px-3 py-0.5 text-[11px] font-bold text-[#123B46]">
              <Users className="h-3.5 w-3.5 text-[#009985]" />
              <span>Humans: {liveHumanCount ?? 0}</span>
            </span>
          )}

          {isRecording && (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#F4A340]/50 bg-[#F4A340]/15 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-[#8A540D]">
              <span className="h-2 w-2 animate-pulse rounded-full bg-rose-500" />
              <span>
                REC {formatDuration(recordingSeconds)} / {formatDuration(maxRecordingSeconds)}
              </span>
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={isActive || isStarting || isProcessing}
            onClick={onStart}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#123B46] px-3.5 py-2 text-xs font-semibold text-white shadow-2xs transition-colors hover:bg-[#0E2F38] disabled:cursor-not-allowed disabled:bg-[#E2EBE8] disabled:text-[#647780]"
          >
            <Video className="h-3.5 w-3.5 text-[#00BFA6]" />
            <span>{isStarting ? 'Starting...' : 'Start Camera'}</span>
          </button>

          <button
            type="button"
            disabled={!isActive && !isStarting}
            onClick={onStop}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#E2EBE8] bg-white px-3.5 py-2 text-xs font-semibold text-[#123B46] transition-colors hover:border-[#F4A340]/60 hover:bg-[#F4A340]/10 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <VideoOff className="h-3.5 w-3.5" />
            <span>Stop Camera</span>
          </button>

          {!isDetecting ? (
            <button
              type="button"
              disabled={!isActive || isRecording || isProcessing}
              onClick={onStartDetection}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#00BFA6] px-3.5 py-2 text-xs font-semibold text-white shadow-2xs transition-colors hover:bg-[#00A892] disabled:cursor-not-allowed disabled:bg-[#E2EBE8] disabled:text-[#647780]"
            >
              <ScanSearch className="h-3.5 w-3.5" />
              <span>Start AI Detection</span>
            </button>
          ) : (
            <button
              type="button"
              onClick={onStopDetection}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#F4A340] px-3.5 py-2 text-xs font-semibold text-white shadow-2xs transition-colors hover:bg-[#DF8E2B]"
            >
              <Square className="h-3.5 w-3.5 fill-current" />
              <span>Stop AI Detection</span>
            </button>
          )}

          <button
            type="button"
            disabled={!isActive || isRecording || isProcessing || isDetecting}
            onClick={onCapturePhoto}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#00BFA6]/45 bg-[#00BFA6]/10 px-3.5 py-2 text-xs font-semibold text-[#123B46] transition-colors hover:bg-[#00BFA6]/20 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Camera className="h-3.5 w-3.5 text-[#009985]" />
            <span>Capture Photo</span>
          </button>

          {!isRecording ? (
            <button
              type="button"
              disabled={!isActive || isProcessing || isDetecting}
              onClick={onStartRecording}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#35B8E8]/50 bg-[#35B8E8]/12 px-3.5 py-2 text-xs font-semibold text-[#123B46] transition-colors hover:bg-[#35B8E8]/22 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <CircleDot className="h-3.5 w-3.5 text-[#1286B5]" />
              <span>Start Recording</span>
            </button>
          ) : (
            <button
              type="button"
              onClick={onStopRecording}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#F4A340] px-3.5 py-2 text-xs font-semibold text-white shadow-2xs transition-colors hover:bg-[#DF8E2B]"
            >
              <Square className="h-3.5 w-3.5 fill-current" />
              <span>Stop Recording</span>
            </button>
          )}
        </div>
      </div>

      <div className="relative bg-[#F4F8F7]/60 p-4">
        <div className={`relative w-full ${isActive ? 'block' : 'hidden'}`}>
          <video
            ref={videoRef}
            autoPlay
            playsInline
            muted
            className="max-h-[480px] w-full rounded-xl bg-[#123B46]/5 object-contain shadow-2xs"
          />
          <canvas
            ref={overlayCanvasRef}
            className="pointer-events-none absolute inset-0 h-full w-full"
          />
        </div>

        {!isActive && (
          <EmptyState
            icon={<Camera className="h-6 w-6" />}
            title={
              isStarting
                ? 'Requesting camera access...'
                : status === 'Error'
                  ? 'Camera preview unavailable'
                  : 'Camera is currently idle'
            }
            description={
              isStarting
                ? 'Please allow camera permission in your browser prompt if requested.'
                : 'Click "Start Camera" above to preview your laptop webcam, run live AI human detection, capture a photo, or record video.'
            }
          />
        )}
      </div>
    </div>
  );
}
