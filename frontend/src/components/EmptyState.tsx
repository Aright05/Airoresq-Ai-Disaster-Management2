import type { ReactNode } from 'react';

interface EmptyStateProps {
  icon: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
}

export function EmptyState({ icon, title, description, action }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#E2EBE8] bg-[#F4F8F7]/70 px-6 py-10 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#123B46]/8 text-[#123B46] ring-1 ring-[#E2EBE8]">
        {icon}
      </div>
      <h3 className="mt-3.5 text-sm font-semibold text-[#172B35]">{title}</h3>
      <p className="mt-1.5 max-w-md text-xs leading-relaxed text-[#647780]">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
