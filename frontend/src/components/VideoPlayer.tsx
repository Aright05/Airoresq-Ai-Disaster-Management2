interface VideoPlayerProps {
  title: string;
  src: string;
  badge?: string;
}

export function VideoPlayer({ title, src, badge }: VideoPlayerProps) {
  return (
    <div className="overflow-hidden rounded-2xl border border-[#E2EBE8] bg-white shadow-xs">
      <div className="flex items-center justify-between border-b border-[#E2EBE8] bg-[#F4F8F7] px-4 py-3">
        <span className="text-xs font-semibold uppercase tracking-wider text-[#123B46]">
          {title}
        </span>
        {badge && (
          <span className="rounded-full bg-[#35B8E8]/15 px-2.5 py-0.5 text-[11px] font-semibold text-[#123B46] ring-1 ring-[#35B8E8]/30">
            {badge}
          </span>
        )}
      </div>
      <div className="bg-[#F4F8F7]/60 p-4">
        <video
          key={src}
          src={src}
          controls
          playsInline
          preload="metadata"
          className="max-h-[460px] w-full rounded-xl bg-[#123B46]/5 object-contain shadow-2xs"
        >
          Your browser does not support HTML5 video playback.
        </video>
      </div>
    </div>
  );
}
