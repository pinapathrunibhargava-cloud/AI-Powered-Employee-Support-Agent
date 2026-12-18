import { useState, type ReactNode } from 'react';
import { LogOut, Menu, X, FlaskConical } from 'lucide-react';
import { BrandMark } from './BrandMark';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { cn, getInitials } from '@/lib/utils';
import type { AuthUser } from '@/types';

export interface SidebarNavItem {
  id: string;
  label: string;
  icon: ReactNode;
  badge?: number | string;
}

interface AppShellProps {
  user: AuthUser;
  isDemoPreview: boolean;
  workspaceLabel: string;
  pageTitle: string;
  pageSubtitle?: string;
  navItems: SidebarNavItem[];
  activeNavId: string;
  onSelectNav: (id: string) => void;
  sidebarExtra?: ReactNode;
  headerActions?: ReactNode;
  onLogout: () => void;
  children: ReactNode;
}

export function AppShell({
  user,
  isDemoPreview,
  workspaceLabel,
  pageTitle,
  pageSubtitle,
  navItems,
  activeNavId,
  onSelectNav,
  sidebarExtra,
  headerActions,
  onLogout,
  children,
}: AppShellProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const sidebarContent = (
    <div className="flex h-full flex-col bg-navy-900 text-slate-200">
      <div className="flex h-16 items-center justify-between border-b border-white/10 px-4">
        <BrandMark inverted />
        <button
          type="button"
          onClick={() => setMobileMenuOpen(false)}
          aria-label="Close navigation menu"
          className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10 lg:hidden"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-4 custom-scrollbar">
        <p className="mb-2 px-2.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          {workspaceLabel}
        </p>
        <nav aria-label="Workspace navigation" className="space-y-1">
          {navItems.map((item) => {
            const isActive = item.id === activeNavId;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  onSelectNav(item.id);
                  setMobileMenuOpen(false);
                }}
                aria-current={isActive ? 'page' : undefined}
                className={cn(
                  'flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-left text-sm font-medium transition-all',
                  isActive
                    ? 'bg-indigo-600/90 text-white shadow-sm ring-1 ring-indigo-400/30'
                    : 'text-slate-300 hover:bg-white/5 hover:text-white'
                )}
              >
                <span className="flex items-center gap-2.5 truncate">
                  <span className={cn(isActive ? 'text-white' : 'text-slate-400')}>
                    {item.icon}
                  </span>
                  <span className="truncate">{item.label}</span>
                </span>
                {item.badge !== undefined ? (
                  <span
                    className={cn(
                      'ml-2 rounded-full px-2 py-0.5 text-[11px] font-semibold tabular-nums',
                      isActive
                        ? 'bg-white/20 text-white'
                        : 'bg-white/10 text-slate-300'
                    )}
                  >
                    {item.badge}
                  </span>
                ) : null}
              </button>
            );
          })}
        </nav>

        {sidebarExtra ? (
          <div className="mt-6 border-t border-white/10 pt-5">{sidebarExtra}</div>
        ) : null}
      </div>

      {/* User profile area */}
      <div className="border-t border-white/10 p-3">
        <div className="flex items-center gap-3 rounded-xl bg-white/5 px-3 py-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-indigo-500/30 text-xs font-semibold text-blue-100 ring-1 ring-indigo-400/30">
            {getInitials(user.name)}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-xs font-semibold text-white">{user.name}</p>
            <p className="truncate text-[11px] text-slate-400">
              {user.title} · {user.department}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={onLogout}
          className="mt-2 flex w-full items-center justify-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-slate-300 transition-colors hover:bg-white/10 hover:text-white"
        >
          <LogOut className="h-3.5 w-3.5" />
          <span>Sign Out</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">{sidebarContent}</aside>

      {/* Mobile Drawer */}
      {mobileMenuOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs"
            onClick={() => setMobileMenuOpen(false)}
          />
          <aside className="relative z-10 w-72 max-w-[85vw] shadow-elevated">
            {sidebarContent}
          </aside>
        </div>
      ) : null}

      {/* Main Content Column */}
      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        {/* Top Navigation Bar */}
        <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation menu"
              className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 lg:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <h1 className="truncate font-display text-base font-bold text-slate-900 sm:text-lg">
                  {pageTitle}
                </h1>
                <Badge variant={user.role === 'hr' ? 'default' : 'info'} className="hidden sm:inline-flex">
                  {workspaceLabel}
                </Badge>
              </div>
              {pageSubtitle ? (
                <p className="hidden truncate text-xs text-slate-500 sm:block">
                  {pageSubtitle}
                </p>
              ) : null}
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {headerActions}
            {isDemoPreview ? (
              <Badge
                variant="warning"
                className="hidden md:inline-flex"
                title="Running with isolated frontend demonstration data — backend not connected"
              >
                <FlaskConical className="h-3 w-3" />
                <span>UI Preview Data</span>
              </Badge>
            ) : null}
            <div className="hidden items-center gap-2.5 border-l border-slate-200 pl-3 sm:flex">
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-indigo-50 text-xs font-semibold text-indigo-700 ring-1 ring-indigo-200">
                {getInitials(user.name)}
              </div>
              <div className="hidden text-left xl:block">
                <p className="text-xs font-semibold leading-tight text-slate-800">
                  {user.name}
                </p>
                <p className="text-[11px] leading-tight text-slate-500">
                  {user.employeeCode}
                </p>
              </div>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={onLogout}
              className="hidden sm:inline-flex"
              aria-label="Sign out"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span>Logout</span>
            </Button>
          </div>
        </header>

        {/* Scrollable Workspace Content */}
        <main className="min-h-0 flex-1 overflow-y-auto custom-scrollbar">{children}</main>
      </div>
    </div>
  );
}
