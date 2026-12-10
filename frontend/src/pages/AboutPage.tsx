import {
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Layers,
  Server,
  ShieldAlert,
} from 'lucide-react';

const TECH_STACK = [
  {
    layer: 'AI Detection Engine',
    details: 'Python 3.12, Ultralytics YOLO11n, CUDA PyTorch, OpenCV, NumPy',
    icon: Cpu,
    accent: 'bg-[#00BFA6]/12 text-[#009985]',
  },
  {
    layer: 'Backend API',
    details: 'FastAPI, Pydantic Schemas, Uvicorn, H.264 MP4 Export',
    icon: Server,
    accent: 'bg-[#35B8E8]/12 text-[#1286B5]',
  },
  {
    layer: 'Frontend Interface',
    details: 'React, TypeScript, Vite, Tailwind CSS, Recharts',
    icon: Layers,
    accent: 'bg-[#123B46]/10 text-[#123B46]',
  },
];

export function AboutPage() {
  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-[#E2EBE8] bg-white p-6 shadow-xs">
        <div className="flex items-start gap-4">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#123B46] text-[#00BFA6] shadow-xs">
            <ShieldAlert className="h-6 w-6" />
          </div>
          <div>
            <span className="inline-block rounded-full bg-[#00BFA6]/12 px-2.5 py-0.5 text-[11px] font-semibold text-[#123B46]">
              Version 1 Architecture
            </span>
            <h2 className="mt-1.5 text-lg font-bold text-[#172B35]">
              AeroResQ AI — Drone-Based Disaster Management System
            </h2>
            <p className="mt-1.5 text-sm leading-relaxed text-[#647780]">
              Version 1 delivers the AI Human Detection Engine, enabling rescue coordinators to screen recorded drone images and videos for visible human presence with bounding boxes, confidence scores, and per-frame counts.
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {TECH_STACK.map((item) => {
          const Icon = item.icon;
          return (
            <div
              key={item.layer}
              className="rounded-2xl border border-[#E2EBE8] bg-white p-5 shadow-xs"
            >
              <div
                className={`flex h-10 w-10 items-center justify-center rounded-xl ${item.accent}`}
              >
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-3.5 text-sm font-bold text-[#172B35]">{item.layer}</h3>
              <p className="mt-1 text-xs leading-relaxed text-[#647780]">{item.details}</p>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        <div className="rounded-2xl border border-[#E2EBE8] bg-white p-6 shadow-xs">
          <div className="mb-3 flex items-center gap-2 text-[#123B46]">
            <CheckCircle2 className="h-5 w-5 text-[#00BFA6]" />
            <h3 className="text-sm font-bold uppercase tracking-wider">
              Version 1 Capabilities
            </h3>
          </div>
          <ul className="space-y-2.5 text-sm text-[#647780]">
            <li>• Image-based visible human detection (COCO person class).</li>
            <li>• Frame-by-frame video human detection with timestamps.</li>
            <li>• Colored bounding boxes, confidence scores, and HUD counts.</li>
            <li>• Annotated image, H.264 MP4 video, and JSON metadata export.</li>
          </ul>
        </div>

        <div className="rounded-2xl border border-[#F4A340]/40 bg-[#F4A340]/8 p-6 shadow-xs">
          <div className="mb-3 flex items-center gap-2 text-[#8A540D]">
            <AlertTriangle className="h-5 w-5 text-[#F4A340]" />
            <h3 className="text-sm font-bold uppercase tracking-wider">
              Decision-Support Boundaries
            </h3>
          </div>
          <ul className="space-y-2.5 text-sm text-[#647780]">
            <li>• Assists human responders and never replaces trained judgement.</li>
            <li>• Does not assess injury, consciousness, or vital signs.</li>
            <li>• Per-frame counts are not unique-person tracking IDs.</li>
            <li>• Pretrained COCO weights require aerial fine-tuning for small top-down targets.</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
