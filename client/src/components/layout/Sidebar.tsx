import { Link, useLocation } from 'react-router-dom';
import { Activity, LogOut, User, X } from 'lucide-react';
import { UserRole } from '@caregate/shared';
import { Button } from '@/components/ui/button';
import { ROLE_CONFIG } from '@/lib/navigation';
import { ROLE_LABELS, type AuthUser } from '@/lib/auth';
import { cn } from '@/lib/utils';

interface SidebarProps {
  user: AuthUser;
  open: boolean;
  onClose: () => void;
  onLogout: () => void;
}

export function Sidebar({ user, open, onClose, onLogout }: SidebarProps) {
  const location = useLocation();
  const config = ROLE_CONFIG[user.role];
  const dashboardPath = config.dashboardPath;

  return (
    <>
      {open && (
        <div className="fixed inset-0 z-40 bg-navy/60 backdrop-blur-sm lg:hidden" onClick={onClose} />
      )}

      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-50 flex w-64 flex-col bg-navy text-white transition-transform duration-200 lg:static lg:translate-x-0',
          open ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-white/10 px-4">
          <Link to={dashboardPath} className="flex items-center gap-2.5" onClick={onClose}>
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal">
              <Activity className="h-4 w-4 text-white" />
            </div>
            <div>
              <span className="text-lg font-semibold">CareGate</span>
              <p className="text-[10px] uppercase tracking-wider text-white/60">{config.shortLabel}</p>
            </div>
          </Link>
          <button className="rounded-md p-1 hover:bg-white/10 lg:hidden" onClick={onClose}>
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto p-3">
          {config.navItems.map((item) => {
            const basePath = item.href.split('#')[0];
            const isActive =
              location.pathname === basePath ||
              (basePath !== dashboardPath && location.pathname.startsWith(basePath));

            return (
              <Link
                key={item.href}
                to={item.href}
                onClick={onClose}
                className={cn(
                  'flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-teal text-white'
                    : 'text-white/70 hover:bg-white/10 hover:text-white',
                )}
              >
                <item.icon className="h-4 w-4 shrink-0" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-white/10 p-4">
          <div className="mb-3 flex items-center gap-3 rounded-lg bg-white/5 px-3 py-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-teal/20">
              <User className="h-4 w-4 text-teal" />
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium">
                {user.firstName} {user.lastName}
              </p>
              <p className="truncate text-xs text-white/50">{ROLE_LABELS[user.role]}</p>
            </div>
          </div>
          <Button
            variant="ghost"
            className="w-full justify-start gap-2 text-white/70 hover:bg-white/10 hover:text-white"
            onClick={onLogout}
          >
            <LogOut className="h-4 w-4" />
            Sign out
          </Button>
        </div>
      </aside>
    </>
  );
}

export function getPortalLabel(role: UserRole): string {
  return ROLE_CONFIG[role]?.shortLabel ?? 'Portal';
}
