import { Moon, ShieldAlert, Sun } from 'lucide-react'
import { useAuth } from '@/hooks/useAuth'
import { useTheme } from '@/hooks/useTheme'
import { Button, Card, CardContent, CardHeader, CardTitle } from '@/components/ui'
import { SAFETY_WARNING } from '@/lib/utils'

export function SettingsPage() {
  const { user } = useAuth()
  const { theme, toggleTheme } = useTheme()

  return (
    <div className="space-y-5 max-w-3xl">
      <div>
        <h1 className="text-xl font-bold tracking-tight">Settings</h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Workspace appearance, account profile, basemap attribution, and safety notice
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Appearance</CardTitle>
        </CardHeader>
        <CardContent className="flex items-center justify-between text-xs">
          <div>
            <div className="font-medium">Color Theme</div>
            <div className="text-slate-400">Current mode: {theme.toUpperCase()}</div>
          </div>
          <Button variant="outline" size="sm" onClick={toggleTheme}>
            {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            Switch to {theme === 'dark' ? 'Light' : 'Dark'} Mode
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Signed-In Account</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-xs">
          <div className="flex justify-between">
            <span className="text-slate-400">Full Name</span>
            <span className="font-medium">{user?.full_name}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Email</span>
            <span className="font-mono text-cyan-500">{user?.email}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Role</span>
            <span className="font-mono font-semibold">{user?.role_name}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Organization</span>
            <span>{user?.organization}</span>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Basemap &amp; Data Attribution</CardTitle>
        </CardHeader>
        <CardContent className="text-xs text-slate-500 dark:text-slate-400 space-y-1.5">
          <p>
            <strong>Street Map:</strong> CARTO Voyager GL style (OpenStreetMap contributors, no API key required).
          </p>
          <p>
            <strong>Satellite Map:</strong> Esri World Imagery tiles (configurable via <code>VITE_MAP_SATELLITE_URL</code>).
          </p>
          <p>
            <strong>Location Search:</strong> OpenStreetMap Nominatim public geocoding.
          </p>
        </CardContent>
      </Card>

      <div className="rounded-xl border border-orange-500/35 bg-orange-500/10 p-4 text-xs text-orange-800 dark:text-orange-200 flex gap-3">
        <ShieldAlert className="h-5 w-5 shrink-0 text-orange-500 mt-0.5" />
        <div>
          <div className="font-semibold mb-1">Safety &amp; Screening Disclaimer</div>
          <p>{SAFETY_WARNING}</p>
        </div>
      </div>
    </div>
  )
}
