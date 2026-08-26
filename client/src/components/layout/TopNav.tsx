import { Link } from 'react-router-dom';
import { Bell, ChevronDown, Menu, Search } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { type AuthUser } from '@/lib/auth';
import { getPortalLabel } from '@/components/layout/Sidebar';

interface TopNavProps {
  user: AuthUser;
  onMenuClick: () => void;
  notificationCount?: number;
}

export function TopNav({ user, onMenuClick, notificationCount = 0 }: TopNavProps) {
  return (
    <header className="sticky top-0 z-30 flex h-16 items-center gap-4 border-b bg-white px-4 shadow-sm lg:px-6">
      <button
        className="rounded-md p-2 text-navy hover:bg-muted lg:hidden"
        onClick={onMenuClick}
        aria-label="Open menu"
      >
        <Menu className="h-5 w-5" />
      </button>

      <div className="hidden flex-1 md:block md:max-w-md">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <input
            type="search"
            placeholder="Search patients, orders, authorizations..."
            className="h-9 w-full rounded-lg border bg-muted/50 pl-9 pr-4 text-sm outline-none ring-teal focus:ring-2"
          />
        </div>
      </div>

      <div className="flex flex-1 items-center justify-end gap-2 sm:gap-3">
        <div className="hidden text-right sm:block">
          <p className="text-sm font-medium text-navy">
            {user.firstName} {user.lastName}
          </p>
          <p className="text-xs text-muted-foreground">{getPortalLabel(user.role)}</p>
        </div>

        <Button variant="ghost" size="icon" className="relative text-navy" asChild>
          <a href="#notifications" aria-label="Notifications">
            <Bell className="h-5 w-5" />
            {notificationCount > 0 && (
              <Badge className="absolute -right-1 -top-1 flex h-5 w-5 items-center justify-center bg-teal p-0 text-[10px] text-white hover:bg-teal">
                {notificationCount}
              </Badge>
            )}
          </a>
        </Button>

        <Link
          to="/select-role"
          className="hidden items-center gap-1 rounded-lg border px-3 py-1.5 text-xs font-medium text-muted-foreground transition-colors hover:border-teal hover:text-teal sm:flex"
        >
          Switch role
          <ChevronDown className="h-3 w-3" />
        </Link>

        <div className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-brand-blue to-teal text-sm font-semibold text-white">
          {user.firstName[0]}
          {user.lastName[0]}
        </div>
      </div>
    </header>
  );
}
