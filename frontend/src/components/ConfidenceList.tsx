import { UserCheck } from 'lucide-react';
import type { DetectionItem } from '../types/detection';
import { EmptyState } from './EmptyState';

interface ConfidenceListProps {
  detections: DetectionItem[];
  title?: string;
}

export function ConfidenceList({
  detections,
  title = 'Individual Detections',
}: ConfidenceListProps) {
  if (detections.length === 0) {
    return (
      <EmptyState
        icon={<UserCheck className="h-5 w-5" />}
        title="No humans detected"
        description="No visible humans exceeded the model confidence threshold in this frame."
      />
    );
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-[#E2EBE8] bg-white shadow-xs">
      <div className="flex items-center justify-between border-b border-[#E2EBE8] bg-[#F4F8F7] px-5 py-3.5">
        <h3 className="text-sm font-semibold text-[#172B35]">{title}</h3>
        <span className="rounded-full bg-[#00BFA6]/15 px-2.5 py-0.5 text-xs font-semibold text-[#123B46]">
          {detections.length} {detections.length === 1 ? 'person' : 'people'}
        </span>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-[#E2EBE8] bg-[#F4F8F7]/60 text-xs uppercase tracking-wider text-[#647780]">
            <tr>
              <th className="px-5 py-3 font-semibold">#</th>
              <th className="px-5 py-3 font-semibold">Class</th>
              <th className="px-5 py-3 font-semibold">Confidence</th>
              <th className="px-5 py-3 font-semibold">Bounding Box (xyxy)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E2EBE8]">
            {detections.map((det, idx) => {
              const pct = Math.round(det.confidence * 1000) / 10;
              return (
                <tr
                  key={`${idx}-${det.bbox_xyxy.join(',')}`}
                  className="transition-colors hover:bg-[#F4F8F7]/70"
                >
                  <td className="px-5 py-3 font-medium text-[#647780]">{idx + 1}</td>
                  <td className="px-5 py-3">
                    <span className="inline-flex rounded-full bg-[#123B46]/8 px-2.5 py-0.5 text-xs font-semibold text-[#123B46]">
                      {det.class_name}
                    </span>
                  </td>
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-3">
                      <div className="h-2 w-24 overflow-hidden rounded-full bg-[#E2EBE8]">
                        <div
                          className="h-full rounded-full bg-[#00BFA6]"
                          style={{ width: `${Math.min(100, Math.max(0, pct))}%` }}
                        />
                      </div>
                      <span className="font-mono text-xs font-semibold text-[#172B35]">
                        {pct.toFixed(1)}%
                      </span>
                    </div>
                  </td>
                  <td className="px-5 py-3 font-mono text-xs text-[#647780]">
                    [{det.bbox_xyxy.map((v) => v.toFixed(1)).join(', ')}]
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
