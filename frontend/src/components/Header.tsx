import { Menu, RefreshCw } from 'lucide-react';
import { useSession } from '../context/SessionContext';
import { StatusIndicator } from './StatusIndicator';

interface HeaderProps {
  title: string;
  subtitle?: string;
  onOpenMobileMenu: () => void;
}

export function Header({ title, subtitle, onOpenMobileMenu }: HeaderProps) {
  const { health, backendOnline, healthLoading, refreshHealth } = useSession();

  const aiDetail = health
    ? `${health.model_name} • ${health.cuda_available ? health.device : 'cpu'}`
    : 'Unavailable';

  return (
    <header className="sticky top-0 z-20 flex min-h-18 flex-wrap items-center justify-between gap-3 border-b border-[#E2EBE8] bg-white/95 px-4 py-3 backdrop-blur-xs sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          className="rounded-xl border border-[#E2EBE8] bg-white p-2 text-[#123B46] transition-colors hover:bg-[#F4F8F7] lg:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>
        <div>
          <h1 className="text-lg font-bold tracking-tight text-[#172B35] sm:text-xl">
            {title}
          </h1>
          {subtitle && (
            <p className="hidden text-xs text-[#647780] sm:block">{subtitle}</p>
          )}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2.5">
        <StatusIndicator
          label={backendOnline ? 'Backend Online' : 'Backend Offline'}
          online={backendOnline}
          loading={healthLoading}
        />
        <StatusIndicator
          label={health?.model_status === 'loaded' ? 'AI Engine Ready' : 'AI Engine Offline'}
          online={health?.model_status === 'loaded'}
          loading={healthLoading}
          detail={aiDetail}
        />
        <button
          type="button"
          onClick={() => void refreshHealth()}
          title="Refresh backend & AI engine status"
          className="inline-flex items-center gap-1.5 rounded-full border border-[#E2EBE8] bg-[#F4F8F7] px-3 py-1.5 text-xs font-semibold text-[#123B46] transition-colors hover:border-[#35B8E8]/50 hover:bg-white"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${healthLoading ? 'animate-spin text-[#00BFA6]' : ''}`} />
          <span className="hidden sm:inline">Refresh</span>
        </button>
      </div>
    </header>
  );
}
