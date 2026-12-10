interface StatusIndicatorProps {
  label: string;
  online: boolean;
  loading?: boolean;
  detail?: string;
}

export function StatusIndicator({ label, online, loading = false, detail }: StatusIndicatorProps) {
  const dotColor = loading
    ? 'bg-[#F4A340] animate-pulse'
    : online
      ? 'bg-[#00BFA6]'
      : 'bg-rose-500';

  const pillClasses = loading
    ? 'border-[#F4A340]/35 bg-[#F4A340]/10 text-[#8A540D]'
    : online
      ? 'border-[#00BFA6]/35 bg-[#00BFA6]/10 text-[#123B46]'
      : 'border-rose-200 bg-rose-50 text-rose-800';

  return (
    <div
      className={`inline-flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-xs font-semibold shadow-2xs transition-colors ${pillClasses}`}
      title={detail}
    >
      <span className={`h-2 w-2 rounded-full ${dotColor}`} />
      <span>{label}</span>
      {detail && (
        <span className="hidden border-l border-current/20 pl-2 text-[11px] font-medium opacity-80 sm:inline">
          {detail}
        </span>
      )}
    </div>
  );
}
