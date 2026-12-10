interface ImagePreviewProps {
  title: string;
  src: string;
  alt: string;
  badge?: string;
}

export function ImagePreview({ title, src, alt, badge }: ImagePreviewProps) {
  return (
    <div className="overflow-hidden rounded-2xl border border-[#E2EBE8] bg-white shadow-xs">
      <div className="flex items-center justify-between border-b border-[#E2EBE8] bg-[#F4F8F7] px-4 py-3">
        <span className="text-xs font-semibold uppercase tracking-wider text-[#123B46]">
          {title}
        </span>
        {badge && (
          <span className="rounded-full bg-[#00BFA6]/15 px-2.5 py-0.5 text-[11px] font-semibold text-[#123B46] ring-1 ring-[#00BFA6]/30">
            {badge}
          </span>
        )}
      </div>
      <div className="flex max-h-[460px] items-center justify-center bg-[#F4F8F7]/60 p-4">
        <img
          src={src}
          alt={alt}
          className="max-h-[420px] w-auto rounded-xl object-contain shadow-2xs"
        />
      </div>
    </div>
  );
}
