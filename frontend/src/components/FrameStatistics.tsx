import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { FrameResult } from '../types/detection';

interface FrameStatisticsProps {
  frames: FrameResult[];
}

export function FrameStatistics({ frames }: FrameStatisticsProps) {
  const chartData = frames.map((f) => ({
    frame: f.frame_number,
    time: `${f.timestamp_seconds.toFixed(2)}s`,
    humans: f.human_count,
  }));

  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-[#E2EBE8] bg-white p-5 shadow-xs">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-[#172B35]">
              Per-Frame Human Count Timeline
            </h3>
            <p className="text-xs text-[#647780]">
              Frame-by-frame visible person detections (no cross-frame tracking IDs).
            </p>
          </div>
          <span className="rounded-full bg-[#35B8E8]/15 px-3 py-1 text-xs font-semibold text-[#123B46]">
            {frames.length} frames
          </span>
        </div>

        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
              <defs>
                <linearGradient id="mintFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#00BFA6" stopOpacity={0.32} />
                  <stop offset="95%" stopColor="#00BFA6" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2EBE8" />
              <XAxis
                dataKey="frame"
                tick={{ fontSize: 11, fill: '#647780' }}
                tickLine={false}
              />
              <YAxis
                allowDecimals={false}
                tick={{ fontSize: 11, fill: '#647780' }}
                tickLine={false}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#FFFFFF',
                  borderColor: '#E2EBE8',
                  borderRadius: '0.75rem',
                  fontSize: '12px',
                  color: '#172B35',
                }}
              />
              <Area
                type="monotone"
                dataKey="humans"
                name="Humans Detected"
                stroke="#123B46"
                strokeWidth={2}
                fill="url(#mintFill)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="overflow-hidden rounded-2xl border border-[#E2EBE8] bg-white shadow-xs">
        <div className="border-b border-[#E2EBE8] bg-[#F4F8F7] px-5 py-3.5">
          <h3 className="text-sm font-semibold text-[#172B35]">
            Frame-by-Frame Breakdown
          </h3>
        </div>
        <div className="max-h-72 overflow-y-auto">
          <table className="w-full text-left text-sm">
            <thead className="sticky top-0 border-b border-[#E2EBE8] bg-[#F4F8F7] text-xs uppercase tracking-wider text-[#647780]">
              <tr>
                <th className="px-5 py-3 font-semibold">Frame</th>
                <th className="px-5 py-3 font-semibold">Timestamp</th>
                <th className="px-5 py-3 font-semibold">Human Count</th>
                <th className="px-5 py-3 font-semibold">Confidences</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2EBE8]">
              {frames.map((frame) => (
                <tr key={frame.frame_number} className="transition-colors hover:bg-[#F4F8F7]/70">
                  <td className="px-5 py-2.5 font-mono text-xs font-medium text-[#123B46]">
                    #{frame.frame_number}
                  </td>
                  <td className="px-5 py-2.5 font-mono text-xs text-[#647780]">
                    {frame.timestamp_seconds.toFixed(2)}s
                  </td>
                  <td className="px-5 py-2.5 font-semibold text-[#172B35]">
                    {frame.human_count}
                  </td>
                  <td className="px-5 py-2.5 text-xs text-[#647780]">
                    {frame.detections.length > 0
                      ? frame.detections
                          .map((d) => `${(d.confidence * 100).toFixed(0)}%`)
                          .join(', ')
                      : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
