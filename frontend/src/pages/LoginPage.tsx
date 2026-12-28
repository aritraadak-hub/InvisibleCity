import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { AlertTriangle, Database, Layers, Lock, ShieldAlert } from 'lucide-react'
import { useAuth } from '@/hooks/useAuth'
import { api } from '@/services/api'
import { Button, Card, CardContent, Input } from '@/components/ui'

export function LoginPage() {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [organization, setOrganization] = useState('Municipal Engineering Cell')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const { login, register } = useAuth()
  const navigate = useNavigate()

  const { data: dbHealth } = useQuery({
    queryKey: ['db-health'],
    queryFn: api.getDbHealth,
    retry: 0,
  })

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      if (mode === 'login') {
        await login(email, password)
      } else {
        await register({ email, password, full_name: fullName, organization })
      }
      navigate('/')
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#060c18] p-4 relative overflow-hidden">
      {/* Subtle geometric grid backdrop */}
      <div
        className="pointer-events-none fixed inset-0 opacity-20"
        style={{
          backgroundImage:
            'linear-gradient(to right, rgba(6,182,212,0.16) 1px, transparent 1px), linear-gradient(to bottom, rgba(6,182,212,0.16) 1px, transparent 1px)',
          backgroundSize: '42px 42px',
        }}
      />

      <div className="relative z-10 w-full max-w-4xl grid md:grid-cols-2 gap-6 items-stretch">
        {/* Left brand panel */}
        <div className="flex flex-col justify-between rounded-2xl border border-cyan-500/20 bg-[#0b1528]/95 p-8 text-slate-200 shadow-2xl">
          <div>
            <div className="flex items-center gap-3 mb-6">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-cyan-500/15 border border-cyan-400/35 text-cyan-400">
                <Layers className="h-6 w-6" />
              </div>
              <div>
                <h1 className="text-xl font-bold tracking-wide text-white">INVISIBLECITY</h1>
                <p className="text-[11px] font-mono uppercase tracking-widest text-cyan-400">
                  Subsurface GIS Command
                </p>
              </div>
            </div>
            <h2 className="text-2xl font-semibold text-white leading-snug mb-3">
              Geospatial intelligence for underground urban infrastructure.
            </h2>
            <p className="text-sm text-slate-400 leading-relaxed mb-6">
              Screen excavation footprints, evaluate utility record uncertainty, audit multi-source
              data quality, and prioritize field verification using PostgreSQL + PostGIS.
            </p>
          </div>

          <div className="space-y-3">
            <div className="rounded-xl border border-slate-700/80 bg-slate-900/70 p-3 text-xs">
              <div className="flex items-center gap-2 font-medium mb-1">
                <Database className="h-4 w-4 text-cyan-400" />
                <span>Database Connection Status</span>
                <span
                  className={`ml-auto rounded-full px-2 py-0.5 text-[10px] font-mono ${
                    dbHealth?.status === 'healthy'
                      ? 'bg-emerald-500/20 text-emerald-300'
                      : dbHealth?.status === 'unconfigured'
                      ? 'bg-amber-500/20 text-amber-300'
                      : 'bg-red-500/20 text-red-300'
                  }`}
                >
                  {dbHealth?.status || 'checking'}
                </span>
              </div>
              <p className="text-slate-400 text-[11px]">
                {dbHealth?.message || 'Connecting to FastAPI backend health endpoint...'}
              </p>
            </div>

            <div className="rounded-xl border border-amber-500/25 bg-amber-500/10 p-3 text-[11px] text-amber-200/90 flex gap-2">
              <ShieldAlert className="h-4 w-4 shrink-0 text-amber-400 mt-0.5" />
              <span>
                Record-based screening platform only. Never confirms absence of buried utilities or
                replaces professional locating.
              </span>
            </div>
          </div>
        </div>

        {/* Right auth card */}
        <Card className="border-slate-800 bg-[#0d1526]/95 text-slate-100 shadow-2xl">
          <CardContent className="p-8">
            <div className="flex items-center gap-2 mb-6">
              <Lock className="h-4 w-4 text-cyan-400" />
              <h3 className="text-lg font-semibold">
                {mode === 'login' ? 'Sign in to Command Centre' : 'Create Viewer Account'}
              </h3>
            </div>

            {error && (
              <div className="mb-4 flex items-start gap-2 rounded-lg border border-red-500/35 bg-red-500/10 p-3 text-xs text-red-300">
                <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === 'register' && (
                <>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium text-slate-300">
                      Full Name
                    </label>
                    <Input
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Priya Nair"
                    />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium text-slate-300">
                      Organization
                    </label>
                    <Input
                      value={organization}
                      onChange={(e) => setOrganization(e.target.value)}
                      placeholder="Municipal Engineering Cell"
                    />
                  </div>
                </>
              )}

              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-300">
                  Email Address
                </label>
                <Input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="engineer@invisiblecity.demo"
                />
              </div>

              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-300">Password</label>
                <Input
                  type="password"
                  required
                  minLength={mode === 'register' ? 8 : 6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                />
              </div>

              <Button type="submit" className="w-full h-10" disabled={loading}>
                {loading
                  ? 'Authenticating...'
                  : mode === 'login'
                  ? 'Sign In'
                  : 'Create Account'}
              </Button>
            </form>

            <div className="mt-5 text-center text-xs text-slate-400">
              {mode === 'login' ? (
                <>
                  Need read-only access?{' '}
                  <button
                    onClick={() => setMode('register')}
                    className="text-cyan-400 hover:underline font-medium cursor-pointer"
                  >
                    Register account
                  </button>
                </>
              ) : (
                <>
                  Already have credentials?{' '}
                  <button
                    onClick={() => setMode('login')}
                    className="text-cyan-400 hover:underline font-medium cursor-pointer"
                  >
                    Sign in
                  </button>
                </>
              )}
            </div>

            <div className="mt-6 rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-[11px] text-slate-400">
              <div className="font-medium text-slate-300 mb-1">Local Seeded Roles</div>
              <div className="font-mono text-[10px] space-y-0.5">
                <div>admin@invisiblecity.demo · Administrator</div>
                <div>engineer@invisiblecity.demo · Engineer</div>
                <div>analyst@invisiblecity.demo · Data Analyst</div>
                <div>viewer@invisiblecity.demo · Viewer</div>
              </div>
              <p className="mt-1.5 text-[10px] text-slate-500">
                Use the password configured in <code className="text-cyan-400">DEMO_USER_PASSWORD</code> when running <code className="text-cyan-400">seed_db.py</code>.
              </p>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
