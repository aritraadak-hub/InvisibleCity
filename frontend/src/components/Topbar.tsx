import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  Bell,
  Bot,
  Database,
  LogOut,
  Menu,
  Moon,
  Search,
  Sun,
} from 'lucide-react'
import { api } from '@/services/api'
import { useAuth } from '@/hooks/useAuth'
import { useTheme } from '@/hooks/useTheme'

export function Topbar({
  onMenuClick,
  onAssistantClick,
}: {
  onMenuClick: () => void
  onAssistantClick: () => void
}) {
  const [search, setSearch] = useState('')
  const navigate = useNavigate()
  const { user, logout } = useAuth()
  const { theme, toggleTheme } = useTheme()

  const { data: dbHealth } = useQuery({
    queryKey: ['db-health'],
    queryFn: api.getDbHealth,
    refetchInterval: 60000,
    retry: 1,
  })

  const { data: notifications } = useQuery({
    queryKey: ['notifications'],
    queryFn: api.getNotifications,
    enabled: Boolean(user),
    refetchInterval: 30000,
  })

  const unreadCount = notifications?.filter((n) => !n.is_read).length ?? 0

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    if (search.trim()) {
      navigate(`/assets?search=${encodeURIComponent(search.trim())}`)
    }
  }

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white/90 px-4 backdrop-blur-md dark:border-slate-800/80 dark:bg-[#0a1222]/90">
      <div className="flex items-center gap-3 flex-1 max-w-xl">
        <button
          onClick={onMenuClick}
          className="lg:hidden rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
          aria-label="Open navigation"
        >
          <Menu className="h-5 w-5" />
        </button>

        <form onSubmit={handleSearch} className="relative flex-1 max-w-md">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search utility ID, street corridor, or ward..."
            className="h-9 w-full rounded-lg border border-slate-200 bg-slate-100/80 pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-cyan-500 focus:bg-white focus:outline-none dark:border-slate-700/80 dark:bg-slate-900/70 dark:text-slate-100 dark:focus:bg-slate-900"
          />
        </form>
      </div>

      <div className="flex items-center gap-2">
        <div
          title={dbHealth?.message || 'Checking PostGIS connection...'}
          className="hidden md:flex items-center gap-1.5 rounded-full border border-slate-200 dark:border-slate-700/80 px-2.5 py-1 text-[11px] font-mono"
        >
          <Database className="h-3.5 w-3.5 text-cyan-500" />
          <span
            className={`h-2 w-2 rounded-full ${
              dbHealth?.status === 'healthy'
                ? 'bg-emerald-500'
                : dbHealth?.database_connected
                ? 'bg-amber-500'
                : 'bg-red-500'
            }`}
          />
          <span className="text-slate-600 dark:text-slate-300">
            {dbHealth?.status === 'healthy'
              ? 'PostGIS'
              : dbHealth?.status === 'unconfigured'
              ? 'DB Unset'
              : 'DB Offline'}
          </span>
        </div>

        <button
          onClick={onAssistantClick}
          className="flex h-9 items-center gap-1.5 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-2.5 text-xs font-medium text-cyan-700 hover:bg-cyan-500/20 dark:text-cyan-300 cursor-pointer"
          title="Open Data Assistant"
        >
          <Bot className="h-4 w-4" />
          <span className="hidden sm:inline">Assistant</span>
        </button>

        <button
          onClick={toggleTheme}
          className="flex h-9 w-9 items-center justify-center rounded-lg text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 cursor-pointer"
          aria-label="Toggle light/dark mode"
        >
          {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </button>

        <button
          onClick={() => navigate('/notifications')}
          className="relative flex h-9 w-9 items-center justify-center rounded-lg text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 cursor-pointer"
          aria-label="Notifications"
        >
          <Bell className="h-4 w-4" />
          {unreadCount > 0 && (
            <span className="absolute right-1.5 top-1.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-cyan-600 px-1 text-[10px] font-bold text-white">
              {unreadCount > 9 ? '9+' : unreadCount}
            </span>
          )}
        </button>

        {user && (
          <div className="ml-1 flex items-center gap-2.5 border-l border-slate-200 pl-3 dark:border-slate-700/80">
            <div className="hidden sm:block text-right leading-tight">
              <div className="text-xs font-semibold text-slate-900 dark:text-slate-100">
                {user.full_name}
              </div>
              <div className="text-[10px] font-mono text-cyan-600 dark:text-cyan-400">
                {user.role_name}
              </div>
            </div>
            <button
              onClick={logout}
              className="flex h-9 w-9 items-center justify-center rounded-lg text-slate-500 hover:bg-red-500/10 hover:text-red-500 cursor-pointer"
              title="Sign out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        )}
      </div>
    </header>
  )
}
