import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  AlertTriangle,
  Database,
  Eye,
  EyeOff,
  Layers,
  Loader2,
  Lock,
  ShieldAlert,
} from 'lucide-react'
import { toast } from 'sonner'
import { useAuth } from '@/hooks/useAuth'
import { api } from '@/services/api'
import { Button, Input } from '@/components/ui'

export function LoginPage() {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [rememberMe, setRememberMe] = useState(true)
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
    if (!email.includes('@')) {
      setError('Please enter a valid email address.')
      return
    }
    if (password.length < (mode === 'register' ? 8 : 6)) {
      setError(
        mode === 'register'
          ? 'Password must be at least 8 characters.'
          : 'Password must be at least 6 characters.'
      )
      return
    }
    setLoading(true)
    try {
      if (mode === 'login') {
        await login(email, password, rememberMe)
        toast.success('Authenticated — welcome to InvisibleCity')
      } else {
        await register({ email, password, full_name: fullName, organization })
        toast.success('Account created with USER access')
      }
      navigate('/')
    } catch (err) {
      const msg = (err as Error).message
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen w-full grid lg:grid-cols-12 bg-[#050b16] text-slate-100 overflow-hidden">
      {/* LEFT PANEL: Animated City & Subsurface Utility Network */}
      <div className="relative hidden lg:flex lg:col-span-7 flex-col justify-between p-10 xl:p-14 border-r border-cyan-500/15 overflow-hidden bg-[#071020]">
        {/* Animated perspective city grid + subsurface conduits */}
        <svg
          className="pointer-events-none absolute inset-0 h-full w-full opacity-55"
          viewBox="0 0 900 720"
          preserveAspectRatio="xMidYMid slice"
          aria-hidden="true"
        >
          <defs>
            <pattern id="ic-grid" width="48" height="48" patternUnits="userSpaceOnUse">
              <path
                d="M 48 0 L 0 0 0 48"
                fill="none"
                stroke="rgba(56,189,248,0.09)"
                strokeWidth="1"
              />
            </pattern>
            <radialGradient id="ic-glow" cx="50%" cy="48%" r="55%">
              <stop offset="0%" stopColor="rgba(6,182,212,0.18)" />
              <stop offset="100%" stopColor="rgba(5,11,22,0)" />
            </radialGradient>
          </defs>
          <rect width="900" height="720" fill="url(#ic-grid)" />
          <rect width="900" height="720" fill="url(#ic-glow)" />

          {/* Faint city block footprints */}
          <g fill="rgba(15,23,42,0.65)" stroke="rgba(148,163,184,0.14)" strokeWidth="1">
            <rect x="70" y="90" width="120" height="80" rx="4" />
            <rect x="230" y="70" width="145" height="95" rx="4" />
            <rect x="420" y="100" width="110" height="75" rx="4" />
            <rect x="575" y="80" width="175" height="105" rx="4" />
            <rect x="95" y="230" width="160" height="100" rx="4" />
            <rect x="300" y="220" width="190" height="125" rx="4" />
            <rect x="540" y="240" width="130" height="90" rx="4" />
            <rect x="115" y="395" width="135" height="95" rx="4" />
            <rect x="310" y="405" width="150" height="110" rx="4" />
            <rect x="515" y="390" width="210" height="105" rx="4" />
          </g>

          {/* Animated underground utility network conduits */}
          <path
            d="M -20 205 L 260 205 L 330 275 L 620 275 L 700 205 L 940 205"
            fill="none"
            stroke="#06b6d4"
            strokeWidth="3"
            strokeDasharray="14 10"
            className="ic-utility-flow"
          />
          <path
            d="M 275 -10 L 275 370 L 495 370 L 495 730"
            fill="none"
            stroke="#a855f7"
            strokeWidth="2.5"
            strokeDasharray="12 12"
            className="ic-utility-flow"
            style={{ animationDuration: '8s' }}
          />
          <path
            d="M -20 530 L 380 530 L 450 460 L 930 460"
            fill="none"
            stroke="#f59e0b"
            strokeWidth="2.4"
            strokeDasharray="10 14"
            className="ic-utility-flow"
            style={{ animationDuration: '5s' }}
          />
          <path
            d="M 650 -10 L 650 350 L 580 420 L 580 730"
            fill="none"
            stroke="#10b981"
            strokeWidth="2.2"
            strokeDasharray="8 12"
            className="ic-utility-flow"
            style={{ animationDuration: '7s' }}
          />
          <path
            d="M -20 355 L 180 355 L 240 420 L 790 420 L 920 340"
            fill="none"
            stroke="#3b82f6"
            strokeWidth="2.4"
            strokeDasharray="16 14"
            className="ic-utility-flow"
            style={{ animationDuration: '9s' }}
          />

          {/* Junction nodes */}
          {[
            [275, 205, '#06b6d4'],
            [330, 275, '#06b6d4'],
            [495, 370, '#a855f7'],
            [450, 460, '#f59e0b'],
            [650, 275, '#10b981'],
            [580, 420, '#3b82f6'],
          ].map(([cx, cy, color], i) => (
            <g key={i}>
              <circle cx={cx as number} cy={cy as number} r="10" fill={`${color}33`} />
              <circle cx={cx as number} cy={cy as number} r="4" fill={color as string} />
            </g>
          ))}
        </svg>

        {/* Top branding */}
        <div className="relative z-10 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-cyan-500/15 border border-cyan-400/40 text-cyan-400 shadow-[0_0_24px_rgba(6,182,212,0.2)]">
            <Layers className="h-6 w-6" />
          </div>
          <div>
            <div className="text-lg font-bold tracking-wider text-white">INVISIBLECITY</div>
            <div className="text-[11px] font-mono uppercase tracking-[0.22em] text-cyan-400">
              Subsurface Geospatial Intelligence
            </div>
          </div>
        </div>

        {/* Center hero statement */}
        <div className="relative z-10 max-w-xl space-y-5">
          <div className="inline-flex items-center gap-2 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3 py-1 text-[11px] font-mono text-cyan-300">
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
            PostgreSQL + PostGIS · 2D &amp; 3D Digital Twin
          </div>
          <h1 className="text-4xl xl:text-5xl font-bold tracking-tight text-white leading-tight">
            See Beneath the City.
          </h1>
          <p className="text-sm xl:text-base text-slate-300/90 leading-relaxed">
            Explore buried water, sewer, stormwater, power, and telecom records in 2D streets and
            interactive 3D cross-sections — screen excavations, audit data quality, and visualize
            uncertainty before breaking ground.
          </p>

          <div className="flex flex-wrap gap-3 pt-2 text-[11px] font-mono">
            {[
              ['Water', '#06b6d4'],
              ['Sewer', '#a855f7'],
              ['Stormwater', '#3b82f6'],
              ['Electricity', '#f59e0b'],
              ['Telecom', '#10b981'],
            ].map(([label, color]) => (
              <span
                key={label}
                className="flex items-center gap-1.5 rounded-full border border-slate-700/80 bg-slate-900/70 px-2.5 py-1 text-slate-300"
              >
                <span className="h-2 w-2 rounded-full" style={{ backgroundColor: color }} />
                {label}
              </span>
            ))}
          </div>
        </div>

        {/* Bottom diagnostics & safety */}
        <div className="relative z-10 flex flex-col sm:flex-row gap-3 max-w-2xl">
          <div className="flex-1 rounded-xl border border-slate-700/70 bg-slate-950/75 p-3 text-xs backdrop-blur-sm">
            <div className="flex items-center gap-2 font-medium mb-1">
              <Database className="h-4 w-4 text-cyan-400" />
              <span>Database Status</span>
              <span
                className={`ml-auto rounded-full px-2 py-0.5 text-[10px] font-mono ${
                  dbHealth?.status === 'healthy'
                    ? 'bg-emerald-500/20 text-emerald-300'
                    : 'bg-amber-500/20 text-amber-300'
                }`}
              >
                {dbHealth?.status || 'checking'}
              </span>
            </div>
            <p className="text-[11px] text-slate-400 truncate">
              {dbHealth?.postgis_version ? `PostGIS ${dbHealth.postgis_version}` : dbHealth?.message}
            </p>
          </div>
          <div className="flex-1 rounded-xl border border-amber-500/25 bg-amber-500/10 p-3 text-[11px] text-amber-200/90 flex gap-2 backdrop-blur-sm">
            <ShieldAlert className="h-4 w-4 shrink-0 text-amber-400 mt-0.5" />
            <span>
              Record-based screening only. Synthetic demo data does not depict real buried utilities.
            </span>
          </div>
        </div>
      </div>

      {/* RIGHT PANEL: Modern Login Card */}
      <div className="lg:col-span-5 flex items-center justify-center p-6 sm:p-10 bg-[#050b16]">
        <div className="w-full max-w-md space-y-6 ic-page-enter">
          {/* Mobile branding */}
          <div className="flex lg:hidden items-center gap-3 mb-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-500/15 border border-cyan-400/35 text-cyan-400">
              <Layers className="h-5 w-5" />
            </div>
            <div>
              <div className="text-base font-bold tracking-wide text-white">INVISIBLECITY</div>
              <div className="text-[10px] font-mono uppercase tracking-widest text-cyan-400">
                See Beneath the City.
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800/90 bg-[#0b1323] p-8 shadow-2xl space-y-6">
            <div>
              <div className="flex items-center gap-2 text-cyan-400 text-xs font-mono uppercase tracking-wider mb-1">
                <Lock className="h-3.5 w-3.5" />
                Secure Access
              </div>
              <h2 className="text-xl font-bold text-white">
                {mode === 'login' ? 'Sign in to InvisibleCity' : 'Create USER Account'}
              </h2>
              <p className="text-xs text-slate-400 mt-1">
                {mode === 'login'
                  ? 'Enter your credentials to access the GIS command centre.'
                  : 'Register for USER access to maps, 3D explorer, and screening tools.'}
              </p>
            </div>

            {error && (
              <div className="flex items-start gap-2 rounded-lg border border-red-500/35 bg-red-500/10 p-3 text-xs text-red-300">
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
                      placeholder="Full name"
                    />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium text-slate-300">
                      Organization
                    </label>
                    <Input
                      value={organization}
                      onChange={(e) => setOrganization(e.target.value)}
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
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@organization.gov"
                />
              </div>

              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-300">Password</label>
                <div className="relative">
                  <Input
                    type={showPassword ? 'text' : 'password'}
                    autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                    required
                    minLength={mode === 'register' ? 8 : 6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter password"
                    className="pr-10"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((s) => !s)}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-cyan-400 cursor-pointer"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              {mode === 'login' && (
                <label className="flex items-center gap-2 text-xs text-slate-400 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={rememberMe}
                    onChange={(e) => setRememberMe(e.target.checked)}
                    className="accent-cyan-500 rounded"
                  />
                  Remember me on this device (7-day session)
                </label>
              )}

              <Button type="submit" className="w-full h-10 text-sm" disabled={loading}>
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Authenticating...
                  </>
                ) : mode === 'login' ? (
                  'Sign In'
                ) : (
                  'Create Account'
                )}
              </Button>
            </form>

            <div className="text-center text-xs text-slate-400">
              {mode === 'login' ? (
                <>
                  New to InvisibleCity?{' '}
                  <button
                    onClick={() => {
                      setError(null)
                      setMode('register')
                    }}
                    className="text-cyan-400 hover:underline font-medium cursor-pointer"
                  >
                    Register USER account
                  </button>
                </>
              ) : (
                <>
                  Already have an account?{' '}
                  <button
                    onClick={() => {
                      setError(null)
                      setMode('login')
                    }}
                    className="text-cyan-400 hover:underline font-medium cursor-pointer"
                  >
                    Sign in
                  </button>
                </>
              )}
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-[11px] text-slate-400 space-y-1">
              <div className="font-medium text-slate-300">Two-Role Platform Access</div>
              <div className="font-mono text-[10px] text-slate-400">
                ADMIN · Full control, imports, users &amp; audit logs
              </div>
              <div className="font-mono text-[10px] text-slate-400">
                USER · Maps, 3D explorer, screening &amp; reports
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
