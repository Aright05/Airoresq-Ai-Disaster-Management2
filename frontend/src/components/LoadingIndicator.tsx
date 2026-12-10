import { Loader2 } from 'lucide-react';

interface LoadingIndicatorProps {
  label: string;
  sublabel?: string;
}

export function LoadingIndicator({ label, sublabel }: LoadingIndicatorProps) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-[#35B8E8]/35 bg-[#35B8E8]/8 p-8 text-center">
      <Loader2 className="h-8 w-8 animate-spin text-[#123B46]" />
      <p className="mt-3 text-sm font-semibold text-[#172B35]">{label}</p>
      {sublabel && <p className="mt-1 text-xs text-[#647780]">{sublabel}</p>}
    </div>
  );
}
