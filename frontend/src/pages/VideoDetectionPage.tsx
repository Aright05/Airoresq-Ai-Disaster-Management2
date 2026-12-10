import {
  Activity,
  Clock,
  Download,
  FileJson,
  Film,
  ScanSearch,
  Users,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import { DetectionSummary } from '../components/DetectionSummary';
import { ErrorMessage } from '../components/ErrorMessage';
import { FrameStatistics } from '../components/FrameStatistics';
import { LoadingIndicator } from '../components/LoadingIndicator';
import { MediaUploader } from '../components/MediaUploader';
import { VideoPlayer } from '../components/VideoPlayer';
import { useSession } from '../context/SessionContext';
import { buildOutputUrl, detectVideo } from '../services/detectionApi';
import type { VideoDetectionResponse } from '../types/detection';

const VIDEO_EXTENSIONS = ['.mp4', '.avi', '.mov', '.mkv', '.webm'];
const MAX_VIDEO_BYTES = 100 * 1024 * 1024;

export function VideoDetectionPage() {
  const { recordActivity } = useSession();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<VideoDetectionResponse | null>(null);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFileSelected = (file: File) => {
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setResult(null);
    setError(null);
  };

  const handleDetect = async () => {
    if (!selectedFile) return;
    setLoading(true);
    setError(null);
    try {
      const data = await detectVideo(selectedFile);
      setResult(data);
      recordActivity({
        mediaType: 'video',
        filename: data.filename,
        humansCount: data.total_detections,
        processingTimeSeconds: data.processing_time_seconds,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Video detection failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-[#E2EBE8] bg-white p-6 shadow-xs">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-[#172B35]">Upload Drone Video</h2>
            <p className="text-xs text-[#647780]">
              Select or drop a recorded drone clip (max 100 MB / 120s) for frame-by-frame detection.
            </p>
          </div>
          <button
            type="button"
            disabled={!selectedFile || loading}
            onClick={() => void handleDetect()}
            className="inline-flex items-center gap-2 rounded-xl bg-[#123B46] px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition-colors hover:bg-[#0E2F38] disabled:cursor-not-allowed disabled:bg-[#E2EBE8] disabled:text-[#647780]"
          >
            <ScanSearch className="h-4 w-4 text-[#00BFA6]" />
            <span>{loading ? 'Processing Video...' : 'Detect Humans'}</span>
          </button>
        </div>

        <MediaUploader
          accept={VIDEO_EXTENSIONS.join(',')}
          allowedExtensions={VIDEO_EXTENSIONS}
          maxSizeBytes={MAX_VIDEO_BYTES}
          mediaLabel="a drone video"
          selectedFile={selectedFile}
          disabled={loading}
          onFileSelected={handleFileSelected}
          onValidationError={(msg) => setError(msg)}
        />
      </div>

      {error && (
        <ErrorMessage
          title="Video Detection Error"
          message={error}
          onDismiss={() => setError(null)}
        />
      )}

      {loading && (
        <LoadingIndicator
          label="Processing video frame by frame..."
          sublabel="Running YOLO11n inference and encoding annotated H.264 MP4 output."
        />
      )}

      {result && (
        <>
          <DetectionSummary
            stats={[
              {
                label: 'Total Frames',
                value: result.total_frames,
                sublabel: `${result.processing_time_seconds.toFixed(2)}s processing`,
                icon: <Film className="h-4 w-4" />,
                accent: 'teal',
              },
              {
                label: 'Total Detections',
                value: result.total_detections,
                sublabel: 'Sum across all frames (no tracking IDs)',
                icon: <Users className="h-4 w-4" />,
                accent: 'mint',
              },
              {
                label: 'Max Humans / Frame',
                value: result.max_humans_per_frame,
                sublabel: 'Peak single-frame count',
                icon: <Activity className="h-4 w-4" />,
                accent: 'cyan',
              },
              {
                label: 'Average / Frame',
                value: result.average_humans_per_frame.toFixed(2),
                sublabel: 'Mean detections per frame',
                icon: <Clock className="h-4 w-4" />,
                accent: 'amber',
              },
            ]}
          />

          <div className="flex flex-wrap items-center gap-3">
            <a
              href={buildOutputUrl(result.annotated_video_url, true)}
              download
              className="inline-flex items-center gap-2 rounded-xl bg-[#00BFA6] px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition-colors hover:bg-[#00A892]"
            >
              <Download className="h-4 w-4" />
              <span>Download Annotated Video</span>
            </a>
            <a
              href={buildOutputUrl(result.metadata_url, true)}
              download
              className="inline-flex items-center gap-2 rounded-xl border border-[#E2EBE8] bg-white px-4 py-2.5 text-sm font-semibold text-[#123B46] transition-colors hover:border-[#35B8E8]/50 hover:bg-[#F4F8F7]"
            >
              <FileJson className="h-4 w-4 text-[#35B8E8]" />
              <span>Download JSON Metadata</span>
            </a>
          </div>
        </>
      )}

      {(previewUrl || result) && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          {previewUrl && (
            <VideoPlayer
              title="Original Input Video"
              src={previewUrl}
              badge="Input"
            />
          )}
          {result && (
            <VideoPlayer
              title="Annotated Detection Video"
              src={buildOutputUrl(result.annotated_video_url)}
              badge={`${result.total_frames} frames`}
            />
          )}
        </div>
      )}

      {result && <FrameStatistics frames={result.frame_results} />}
    </div>
  );
}
