import { NavLink } from 'react-router-dom'
import {
  Activity,
  AlertTriangle,
  Bell,
  ClipboardCheck,
  Database,
  FileText,
  Layers,
  LayoutDashboard,
  Map,
  Pickaxe,
  ShieldCheck,
  SlidersHorizontal,
  X,
} from 'lucide-react'
import { cn } from '@/lib/utils'

export const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/map', label: 'Infrastructure Map', icon: Map },
  { to: '/assets', label: 'Utility Assets', icon: Layers },
  { to: '/data-quality', label: 'Data Quality', icon: AlertTriangle },
  { to: '/uncertainty', label: 'Uncertainty Analysis', icon: Activity },
  { to: '/excavation-planner', label: 'Excavation Planner', icon: Pickaxe },
  { to: '/inspection-priorities', label: 'Inspection Priorities', icon: ClipboardCheck },
  { to: '/reports', label: 'Reports', icon: FileText },
  { to: '/data-sources', label: 'Data Sources', icon: Database },
  { to: '/notifications', label: 'Notifications', icon: Bell },
  { to: '/administration', label: 'Administration', icon: SlidersHorizontal },
  { to: '/audit-logs', label: 'Audit Logs', icon: ShieldCheck },
]

export function Sidebar({
  open,
  onClose,
}: {
  open: boolean
  onClose: () => void
}) {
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
          'fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-[#081020] text-slate-300 border-r border-cyan-500/15 transition-transform duration-200 lg:static lg:translate-x-0',
          open ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="flex h-16 items-center justify-between px-5 border-b border-slate-800/80">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-cyan-500/15 border border-cyan-400/35 text-cyan-400">
              <Layers className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-wide text-white">INVISIBLECITY</div>
              <div className="text-[10px] font-mono uppercase tracking-widest text-cyan-400/85">
                Subsurface GIS
              </div>
            </div>
          </div>
          <button
            onClick={onClose}
            className="lg:hidden text-slate-400 hover:text-white p-1"
            aria-label="Close sidebar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto py-4 px-3 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={onClose}
              className={({ isActive }) =>
                cn(
                  'group flex items-center gap-3 rounded-lg px-3 py-2 text-xs font-medium transition-colors',
                  isActive
                    ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 shadow-[inset_2px_0_0_#06b6d4]'
                    : 'text-slate-400 hover:bg-slate-800/70 hover:text-slate-100 border border-transparent'
                )
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span className="truncate">{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-3 border-t border-slate-800/80">
          <div className="rounded-lg bg-slate-900/90 border border-slate-800 p-3 text-[11px] leading-relaxed">
            <div className="font-semibold text-amber-400 mb-0.5">Synthetic Demo Notice</div>
            <p className="text-slate-400">
              Navapur dataset is fictional. Screening tool only — never confirms absence of utilities.
            </p>
          </div>
        </div>
      </aside>
    </>
  )
}
