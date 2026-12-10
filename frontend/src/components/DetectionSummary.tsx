import type { ReactNode } from 'react';

export interface SummaryStat {
  label: string;
  value: string | number;
  sublabel?: string;
  icon?: ReactNode;
  accent?: 'teal' | 'mint' | 'cyan' | 'amber';
}

export function DetectionSummary({ stats }: { stats: SummaryStat[] }) {
  const colClass =
    stats.length === 3
      ? 'grid-cols-1 sm:grid-cols-3'
      : 'grid-cols-1 sm:grid-cols-2 xl:grid-cols-4';

  return (
    <div className={`grid gap-4 ${colClass}`}>
      {stats.map((stat) => {
        const iconStyle =
          stat.accent === 'mint'
            ? 'bg-[#00BFA6]/12 text-[#009985] ring-1 ring-[#00BFA6]/25'
            : stat.accent === 'cyan'
              ? 'bg-[#35B8E8]/12 text-[#1286B5] ring-1 ring-[#35B8E8]/25'
              : stat.accent === 'amber'
                ? 'bg-[#F4A340]/15 text-[#B56D10] ring-1 ring-[#F4A340]/30'
                : 'bg-[#123B46]/10 text-[#123B46] ring-1 ring-[#123B46]/20';

        return (
          <div
            key={stat.label}
            className="rounded-2xl border border-[#E2EBE8] bg-white p-5 shadow-xs transition-all duration-150 hover:border-[#35B8E8]/40 hover:shadow-sm"
          >
            <div className="flex items-center justify-between gap-3">
              <p className="text-xs font-semibold uppercase tracking-wider text-[#647780]">
                {stat.label}
              </p>
              {stat.icon && (
                <div className={`flex h-9 w-9 items-center justify-center rounded-xl ${iconStyle}`}>
                  {stat.icon}
                </div>
              )}
            </div>
            <p className="mt-3 text-2xl font-bold tracking-tight text-[#172B35]">
              {stat.value}
            </p>
            {stat.sublabel && (
              <p className="mt-1 truncate text-xs text-[#647780]" title={stat.sublabel}>
                {stat.sublabel}
              </p>
            )}
          </div>
        );
      })}
    </div>
  );
}
