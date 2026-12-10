import { Clock, Cpu, Download, FileJson, ScanSearch, Users } from 'lucide-react';
import { useEffect, useState } from 'react';
import { ConfidenceList } from '../components/ConfidenceList';
import { DetectionSummary } from '../components/DetectionSummary';
import { ErrorMessage } from '../components/ErrorMessage';
import { ImagePreview } from '../components/ImagePreview';
import { LoadingIndicator } from '../components/LoadingIndicator';
import { MediaUploader } from '../components/MediaUploader';
import { useSession } from '../context/SessionContext';
import { buildOutputUrl, detectImage } from '../services/detectionApi';
import type { ImageDetectionResponse } from '../types/detection';

const IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.bmp', '.webp'];
const MAX_IMAGE_BYTES = 15 * 1024 * 1024;

export function ImageDetectionPage() {
  const { recordActivity, health } = useSession();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ImageDetectionResponse | null>(null);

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
      const data = await detectImage(selectedFile);
      setResult(data);
      recordActivity({
        mediaType: 'image',
        filename: data.filename,
        humansCount: data.total_humans,
        processingTimeSeconds: data.processing_time_seconds,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Image detection failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-[#E2EBE8] bg-white p-6 shadow-xs">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-[#172B35]">Upload Drone Image</h2>
            <p className="text-xs text-[#647780]">
              Select or drop an aerial RGB image to detect visible humans.
            </p>
          </div>
          <button
            type="button"
            disabled={!selectedFile || loading}
            onClick={() => void handleDetect()}
            className="inline-flex items-center gap-2 rounded-xl bg-[#123B46] px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition-colors hover:bg-[#0E2F38] disabled:cursor-not-allowed disabled:bg-[#E2EBE8] disabled:text-[#647780]"
          >
            <ScanSearch className="h-4 w-4 text-[#00BFA6]" />
            <span>{loading ? 'Detecting Humans...' : 'Detect Humans'}</span>
          </button>
        </div>

        <MediaUploader
          accept={IMAGE_EXTENSIONS.join(',')}
          allowedExtensions={IMAGE_EXTENSIONS}
          maxSizeBytes={MAX_IMAGE_BYTES}
          mediaLabel="a drone image"
          selectedFile={selectedFile}
          disabled={loading}
          onFileSelected={handleFileSelected}
          onValidationError={(msg) => setError(msg)}
        />
      </div>

      {error && (
        <ErrorMessage
          title="Image Detection Error"
          message={error}
          onDismiss={() => setError(null)}
        />
      )}

      {loading && (
        <LoadingIndicator
          label="Running YOLO11n human detection..."
          sublabel="Uploading image and generating annotated bounding boxes."
        />
      )}

      {result && (
        <>
          <DetectionSummary
            stats={[
              {
                label: 'Total Humans Detected',
                value: result.total_humans,
                sublabel: result.filename,
                icon: <Users className="h-4 w-4" />,
                accent: 'mint',
              },
              {
                label: 'Processing Time',
                value: `${result.processing_time_seconds.toFixed(2)}s`,
                sublabel: 'End-to-end API inference',
                icon: <Clock className="h-4 w-4" />,
                accent: 'cyan',
              },
              {
                label: 'Model & Device',
                value: health?.model_name ?? 'yolo11n.pt',
                sublabel: health ? `${health.device}` : 'Backend inference',
                icon: <Cpu className="h-4 w-4" />,
                accent: 'teal',
              },
            ]}
          />

          <div className="flex flex-wrap items-center gap-3">
            <a
              href={buildOutputUrl(result.annotated_image_url, true)}
              download
              className="inline-flex items-center gap-2 rounded-xl bg-[#00BFA6] px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition-colors hover:bg-[#00A892]"
            >
              <Download className="h-4 w-4" />
              <span>Download Annotated Image</span>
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
            <ImagePreview
              title="Original Input Image"
              src={previewUrl}
              alt={selectedFile?.name ?? 'Original image'}
              badge="Input"
            />
          )}
          {result && (
            <ImagePreview
              title="Annotated Detection Output"
              src={buildOutputUrl(result.annotated_image_url)}
              alt={`Annotated ${result.filename}`}
              badge={`${result.total_humans} detected`}
            />
          )}
        </div>
      )}

      {result && (
        <ConfidenceList
          detections={result.detections}
          title="Detected Humans & Bounding Boxes"
        />
      )}
    </div>
  );
}
