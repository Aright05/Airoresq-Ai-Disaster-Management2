import {
  Activity,
  ArrowRight,
  Camera,
  Cpu,
  Image as ImageIcon,
  Layers,
  Radar,
  Users,
  Video,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { DetectionSummary } from '../components/DetectionSummary';
import { EmptyState } from '../components/EmptyState';
import { ErrorMessage } from '../components/ErrorMessage';
import { useSession } from '../context/SessionContext';

export function DashboardPage() {
  const {
    health,
    backendOnline,
    healthError,
    activities,
    totalProcessedMedia,
    totalDetectedHumans,
  } = useSession();

  const stats = [
    {
      label: 'Processed Media',
      value: totalProcessedMedia,
      sublabel: 'Images & videos analyzed this session',
      icon: <Layers className="h-4 w-4" />,
      accent: 'teal' as const,
    },
    {
      label: 'Detected Humans',
      value: totalDetectedHumans,
      sublabel: 'Cumulative detections in session',
      icon: <Users className="h-4 w-4" />,
      accent: 'mint' as const,
    },
    {
      label: 'Backend Connection',
      value: backendOnline ? 'Connected' : 'Offline',
      sublabel: backendOnline ? `Python ${health?.python_version ?? ''}` : 'FastAPI server unreachable',
      icon: <Activity className="h-4 w-4" />,
      accent: backendOnline ? ('mint' as const) : ('amber' as const),
    },
    {
      label: 'AI Inference Device',
      value: health?.cuda_available ? health.device.toUpperCase() : health ? 'CPU' : 'N/A',
      sublabel: health?.gpu_name || health?.model_name || 'Awaiting backend health',
      icon: <Cpu className="h-4 w-4" />,
      accent: 'cyan' as const,
    },
  ];

  return (
    <div className="space-y-6">
      {healthError && (
        <ErrorMessage
          title="Backend Connection Unavailable"
          message={healthError}
        />
      )}

      <DetectionSummary stats={stats} />

      <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
        <Link
          to="/image-detection"
          className="group relative overflow-hidden rounded-2xl border border-[#E2EBE8] bg-white p-6 shadow-xs transition-all duration-150 hover:border-[#00BFA6]/50 hover:shadow-md"
        >
          <div className="absolute inset-x-0 top-0 h-1 bg-[#00BFA6]" />
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-start gap-4">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#00BFA6]/12 text-[#009985] ring-1 ring-[#00BFA6]/25">
                <ImageIcon className="h-6 w-6" />
              </div>
              <div>
                <span className="inline-block rounded-full bg-[#00BFA6]/12 px-2.5 py-0.5 text-[11px] font-semibold text-[#123B46]">
                  Static Frame Analysis
                </span>
                <h2 className="mt-2 text-base font-bold text-[#172B35]">Image Detection</h2>
                <p className="mt-1 text-sm leading-relaxed text-[#647780]">
                  Upload a drone image to detect visible humans, inspect bounding boxes, and export JSON.
                </p>
              </div>
            </div>
            <ArrowRight className="h-5 w-5 shrink-0 text-[#647780] transition-transform duration-150 group-hover:translate-x-1 group-hover:text-[#00BFA6]" />
          </div>
        </Link>

        <Link
          to="/video-detection"
          className="group relative overflow-hidden rounded-2xl border border-[#E2EBE8] bg-white p-6 shadow-xs transition-all duration-150 hover:border-[#35B8E8]/60 hover:shadow-md"
        >
          <div className="absolute inset-x-0 top-0 h-1 bg-[#35B8E8]" />
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-start gap-4">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#35B8E8]/12 text-[#1286B5] ring-1 ring-[#35B8E8]/25">
                <Video className="h-6 w-6" />
              </div>
              <div>
                <span className="inline-block rounded-full bg-[#35B8E8]/12 px-2.5 py-0.5 text-[11px] font-semibold text-[#123B46]">
                  Frame-by-Frame Stream
                </span>
                <h2 className="mt-2 text-base font-bold text-[#172B35]">Video Detection</h2>
                <p className="mt-1 text-sm leading-relaxed text-[#647780]">
                  Process recorded drone clips frame-by-frame, inspect timelines, and download H.264 MP4s.
                </p>
              </div>
            </div>
            <ArrowRight className="h-5 w-5 shrink-0 text-[#647780] transition-transform duration-150 group-hover:translate-x-1 group-hover:text-[#35B8E8]" />
          </div>
        </Link>

        <Link
          to="/live-camera"
          className="group relative overflow-hidden rounded-2xl border border-[#E2EBE8] bg-white p-6 shadow-xs transition-all duration-150 hover:border-[#123B46]/40 hover:shadow-md"
        >
          <div className="absolute inset-x-0 top-0 h-1 bg-[#123B46]" />
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-start gap-4">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#123B46]/10 text-[#123B46] ring-1 ring-[#123B46]/20">
                <Camera className="h-6 w-6" />
              </div>
              <div>
                <span className="inline-block rounded-full bg-[#123B46]/10 px-2.5 py-0.5 text-[11px] font-semibold text-[#123B46]">
                  Local Webcam Feed
                </span>
                <h2 className="mt-2 text-base font-bold text-[#172B35]">Live Camera</h2>
                <p className="mt-1 text-sm leading-relaxed text-[#647780]">
                  Open the laptop webcam preview with start/stop stream controls and permission checks.
                </p>
              </div>
            </div>
            <ArrowRight className="h-5 w-5 shrink-0 text-[#647780] transition-transform duration-150 group-hover:translate-x-1 group-hover:text-[#123B46]" />
          </div>
        </Link>
      </div>

      <div className="rounded-2xl border border-[#E2EBE8] bg-white p-6 shadow-xs">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-base font-bold text-[#172B35]">Recent Detection Activity</h2>
            <p className="text-xs text-[#647780]">
              Live session log of processed images and videos.
            </p>
          </div>
          {activities.length > 0 && (
            <span className="rounded-full bg-[#123B46]/8 px-3 py-1 text-xs font-semibold text-[#123B46]">
              {activities.length} {activities.length === 1 ? 'entry' : 'entries'}
            </span>
          )}
        </div>

        {activities.length === 0 ? (
          <EmptyState
            icon={<Radar className="h-5 w-5" />}
            title="No detections run in this session yet"
            description="Upload a drone image or recorded video to begin human detection. Verified session results will appear here automatically."
            action={
              <div className="flex flex-wrap justify-center gap-2.5">
                <Link
                  to="/image-detection"
                  className="rounded-xl bg-[#123B46] px-4 py-2 text-xs font-semibold text-white shadow-2xs transition-colors hover:bg-[#0E2F38]"
                >
                  Detect in Image
                </Link>
                <Link
                  to="/video-detection"
                  className="rounded-xl border border-[#E2EBE8] bg-white px-4 py-2 text-xs font-semibold text-[#123B46] transition-colors hover:border-[#35B8E8]/50 hover:bg-[#F4F8F7]"
                >
                  Detect in Video
                </Link>
              </div>
            }
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[#E2EBE8] bg-[#F4F8F7] text-xs uppercase tracking-wider text-[#647780]">
                <tr>
                  <th className="px-4 py-3 font-semibold">Type</th>
                  <th className="px-4 py-3 font-semibold">Filename</th>
                  <th className="px-4 py-3 font-semibold">Detections</th>
                  <th className="px-4 py-3 font-semibold">Processing Time</th>
                  <th className="px-4 py-3 font-semibold">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2EBE8]">
                {activities.map((item) => (
                  <tr key={item.id} className="transition-colors hover:bg-[#F4F8F7]/70">
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${
                          item.mediaType === 'image'
                            ? 'bg-[#00BFA6]/12 text-[#123B46]'
                            : 'bg-[#35B8E8]/15 text-[#123B46]'
                        }`}
                      >
                        {item.mediaType}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-medium text-[#172B35]">{item.filename}</td>
                    <td className="px-4 py-3 font-semibold text-[#123B46]">{item.humansCount}</td>
                    <td className="px-4 py-3 font-mono text-xs text-[#647780]">
                      {item.processingTimeSeconds.toFixed(2)}s
                    </td>
                    <td className="px-4 py-3 text-xs text-[#647780]">
                      {new Date(item.timestampIso).toLocaleTimeString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
