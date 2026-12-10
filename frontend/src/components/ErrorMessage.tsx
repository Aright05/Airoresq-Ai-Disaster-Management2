import { AlertTriangle } from 'lucide-react';

interface ErrorMessageProps {
  title?: string;
  message: string;
  onDismiss?: () => void;
}

export function ErrorMessage({
  title = 'Processing Error',
  message,
  onDismiss,
}: ErrorMessageProps) {
  return (
    <div
      role="alert"
      className="flex items-start justify-between gap-3 rounded-2xl border border-[#F4A340]/45 bg-[#F4A340]/12 p-4 text-[#172B35] shadow-2xs"
    >
      <div className="flex items-start gap-3">
        <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#F4A340]/20 text-[#9A5B0A]">
          <AlertTriangle className="h-4 w-4" />
        </div>
        <div>
          <h3 className="text-sm font-semibold text-[#172B35]">{title}</h3>
          <p className="mt-0.5 text-sm text-[#647780]">{message}</p>
        </div>
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="rounded-lg px-2.5 py-1 text-xs font-semibold text-[#123B46] transition-colors hover:bg-[#F4A340]/20"
        >
          Dismiss
        </button>
      )}
    </div>
  );
}
