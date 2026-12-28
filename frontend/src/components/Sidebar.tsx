import { NavLink } from 'react-router-dom'
import {
  Activity,
  AlertTriangle,
  Bell,
  Box,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  Database,
  FileText,
  Layers,
  LayoutDashboard,
  Map,
  Pickaxe,
  Settings,
  ShieldCheck,
  Users,
  X,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { useAuth } from '@/hooks/useAuth'

export const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, adminOnly: false },
  { to: '/map', label: 'Infrastructure Map', icon: Map, adminOnly: false },
  { to: '/underground', label: 'Underground Explorer', icon: Box, adminOnly: false },
  { to: '/assets', label: 'Utility Assets', icon: Layers, adminOnly: false },
  { to: '/data-quality', label: 'Data Quality', icon: AlertTriangle, adminOnly: false },
  { to: '/uncertainty', label: 'Uncertainty Analysis', icon: Activity, adminOnly: false },
  { to: '/excavation-planner', label: 'Excavation Planner', icon: Pickaxe, adminOnly: false },
  { to: '/inspection-priorities', label: 'Inspection Priorities', icon: ClipboardCheck, adminOnly: false },
  { to: '/reports', label: 'Reports', icon: FileText, adminOnly: false },
  { to: '/data-sources', label: 'Data Sources', icon: Database, adminOnly: false },
  { to: '/notifications', label: 'Notifications', icon: Bell, adminOnly: false },
  { to: '/user-management', label: 'User Management', icon: Users, adminOnly: true },
  { to: '/audit-logs', label: 'Audit Logs', icon: ShieldCheck, adminOnly: true },
  { to: '/settings', label: 'Settings', icon: Settings, adminOnly: false },
]

export function Sidebar({
  open,
  collapsed,
  onToggleCollapse,
  onClose,
}: {
  open: boolean
  collapsed: boolean
  onToggleCollapse: () => void
  onClose: () => void
}) {
  const { isAdmin } = useAuth()
  const items = NAV_ITEMS.filter((item) => !item.adminOnly || isAdmin)

  return (
    <>
      {open && (
        <div
          className="fixed inset-0 z-30 bg-slate-950/60 lg:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-40 flex flex-col bg-[#081020] text-slate-300 border-r border-cyan-500/15 transition-all duration-200 lg:static lg:translate-x-0',
          collapsed ? 'w-[72px]' : 'w-64',
          open ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="flex h-16 items-center justify-between px-4 border-b border-slate-800/80">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-cyan-500/15 border border-cyan-400/35 text-cyan-400">
              <Layers className="h-5 w-5" />
            </div>
            {!collapsed && (
              <div className="min-w-0">
                <div className="text-sm font-bold tracking-wide text-white truncate">
                  INVISIBLECITY
                </div>
                <div className="text-[10px] font-mono uppercase tracking-widest text-cyan-400/85">
                  See Beneath the City
                </div>
              </div>
            )}
          </div>
          <button
            onClick={onClose}
            className="lg:hidden text-slate-400 hover:text-white p-1"
            aria-label="Close sidebar"
          >
            <X className="h-5 w-5" />
          </button>
          <button
            onClick={onToggleCollapse}
            className="hidden lg:flex h-7 w-7 items-center justify-center rounded-md text-slate-400 hover:bg-slate-800 hover:text-cyan-300 cursor-pointer"
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto py-3 px-2.5 space-y-1">
          {items.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              title={collapsed ? label : undefined}
              onClick={onClose}
              className={({ isActive }) =>
                cn(
                  'group flex items-center gap-3 rounded-lg px-2.5 py-2 text-xs font-medium transition-all',
                  collapsed && 'justify-center px-0',
                  isActive
                    ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 shadow-[inset_2px_0_0_#06b6d4]'
                    : 'text-slate-400 hover:bg-slate-800/70 hover:text-slate-100 border border-transparent'
                )
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              {!collapsed && <span className="truncate">{label}</span>}
            </NavLink>
          ))}
        </nav>

        {!collapsed && (
          <div className="p-3 border-t border-slate-800/80">
            <div className="rounded-lg bg-slate-900/90 border border-slate-800 p-3 text-[11px] leading-relaxed">
              <div className="font-semibold text-amber-400 mb-0.5">Synthetic Demo Notice</div>
              <p className="text-slate-400">
                Real basemap geography does not mean synthetic records represent buried utilities.
              </p>
            </div>
          </div>
        )}
      </aside>
    </>
  )
}
