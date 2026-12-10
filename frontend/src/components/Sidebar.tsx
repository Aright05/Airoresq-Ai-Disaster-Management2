import {
  Camera,
  Image as ImageIcon,
  Info,
  LayoutDashboard,
  Radio,
  ShieldAlert,
  Video,
  X,
} from 'lucide-react';
import { NavLink } from 'react-router-dom';

interface SidebarProps {
  mobileOpen: boolean;
  onClose: () => void;
}

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/image-detection', label: 'Image Detection', icon: ImageIcon },
  { to: '/video-detection', label: 'Video Detection', icon: Video },
  { to: '/live-camera', label: 'Live Camera', icon: Camera },
  { to: '/about', label: 'About Project', icon: Info },
];

export function Sidebar({ mobileOpen, onClose }: SidebarProps) {
  const linkClasses = ({ isActive }: { isActive: boolean }) =>
    `group relative flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all duration-150 ${
      isActive
        ? 'bg-[#00BFA6]/12 text-[#123B46] font-semibold ring-1 ring-[#00BFA6]/30'
        : 'text-[#647780] hover:bg-[#F4F8F7] hover:text-[#172B35]'
    }`;

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 z-30 bg-[#123B46]/25 backdrop-blur-[1px] lg:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-68 flex-col border-r border-[#E2EBE8] bg-white transition-transform duration-200 lg:static lg:translate-x-0 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-18 items-center justify-between bg-[#123B46] px-5 text-white">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#00BFA6]/20 text-[#00BFA6] ring-1 ring-[#00BFA6]/40">
              <ShieldAlert className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-bold tracking-tight text-white">AeroResQ AI</p>
              <div className="mt-0.5 flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-[#00BFA6]" />
                <p className="text-[11px] font-medium text-[#35B8E8]">Rescue Vision v1</p>
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation menu"
            className="rounded-lg p-1.5 text-white/70 transition-colors hover:bg-white/10 hover:text-white lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="px-4 pt-5 pb-2">
          <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-[#647780]">
            Operations
          </p>
        </div>

        <nav className="flex-1 space-y-1.5 px-4">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                onClick={onClose}
                className={linkClasses}
              >
                {({ isActive }) => (
                  <>
                    <span
                      className={`flex h-8 w-8 items-center justify-center rounded-lg transition-colors ${
                        isActive
                          ? 'bg-[#00BFA6] text-white shadow-2xs'
                          : 'bg-[#F4F8F7] text-[#647780] group-hover:bg-[#E2EBE8]/70 group-hover:text-[#123B46]'
                      }`}
                    >
                      <Icon className="h-4 w-4 shrink-0" />
                    </span>
                    <span>{item.label}</span>
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-[#E2EBE8] p-4">
          <div className="rounded-xl border border-[#E2EBE8] bg-[#F4F8F7] p-3.5">
            <div className="flex items-center gap-2 text-xs font-semibold text-[#123B46]">
              <Radio className="h-3.5 w-3.5 text-[#00BFA6]" />
              <span>Decision-Support Scope</span>
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-[#647780]">
              Assists rescue teams by detecting visible humans in aerial drone imagery.
            </p>
          </div>
        </div>
      </aside>
    </>
  );
}
