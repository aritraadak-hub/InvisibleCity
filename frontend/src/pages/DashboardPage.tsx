import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  GitCompareArrows,
  Layers,
  Pickaxe,
  Ruler,
  ShieldAlert,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from '@/services/api'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui'
import { InfrastructureMapView } from '@/maps/InfrastructureMapView'
import { formatDateTime } from '@/lib/utils'

function KpiCard({
  label,
  value,
  sub,
  icon: Icon,
  accent,
}: {
  label: string
  value: string | number
  sub?: string
  icon: React.ComponentType<{ className?: string }>
  accent: string
}) {
  return (
    <Card className="hover:border-cyan-500/40 transition-colors">
      <CardContent className="p-4">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-[11px] font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
              {label}
            </p>
            <p className="mt-1.5 text-2xl font-bold font-mono text-slate-900 dark:text-white">
              {value}
            </p>
            {sub && <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">{sub}</p>}
          </div>
          <div className={`rounded-lg p-2.5 ${accent}`}>
            <Icon className="h-4 w-4" />
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

export function DashboardPage() {
  const { data: summary, isLoading, error } = useQuery({
    queryKey: ['dashboard-summary'],
    queryFn: api.getDashboardSummary,
  })
  const { data: mapFeatures } = useQuery({
    queryKey: ['map-features-preview'],
    queryFn: () => api.getMapFeatures({}),
  })
  const { data: mapExcavations } = useQuery({
    queryKey: ['map-excavations'],
    queryFn: api.getMapExcavations,
  })

  if (isLoading) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-8 w-64 rounded bg-slate-200 dark:bg-slate-800" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="h-24 rounded-xl bg-slate-200 dark:bg-slate-800" />
          ))}
        </div>
      </div>
    )
  }

  if (error || !summary) {
    return (
      <Card className="border-red-500/30 bg-red-500/5">
        <CardContent className="p-6 text-sm text-red-500">
          Failed to load dashboard data from PostgreSQL API: {(error as Error)?.message}
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">
            Infrastructure Command Dashboard
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Live metrics aggregated directly from Render PostgreSQL &amp; PostGIS
          </p>
        </div>
        <div className="flex items-center gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-1.5 text-[11px] text-amber-800 dark:text-amber-300">
          <ShieldAlert className="h-3.5 w-3.5 shrink-0" />
          <span>Synthetic Demo Dataset · Fictional Navapur Sector</span>
        </div>
      </div>

      {/* 8 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          label="Total Utility Assets"
          value={summary.total_assets}
          sub="Across 6 utility layers"
          icon={Layers}
          accent="bg-cyan-500/15 text-cyan-500"
        />
        <KpiCard
          label="Total Network Length"
          value={`${summary.total_network_length_km.toFixed(2)} km`}
          sub="Computed via PostGIS ST_Length"
          icon={Ruler}
          accent="bg-teal-500/15 text-teal-500"
        />
        <KpiCard
          label="Open Quality Issues"
          value={summary.open_quality_issues}
          sub={`${summary.total_quality_issues} total detected`}
          icon={AlertTriangle}
          accent="bg-amber-500/15 text-amber-500"
        />
        <KpiCard
          label="Verified Assets"
          value={summary.verified_assets}
          sub={`${summary.approximate_assets} approximate`}
          icon={CheckCircle2}
          accent="bg-emerald-500/15 text-emerald-500"
        />
        <KpiCard
          label="Unverified / Unknown"
          value={summary.unverified_assets + summary.unknown_assets}
          sub={`${summary.unverified_assets} unverified · ${summary.unknown_assets} unknown`}
          icon={Activity}
          accent="bg-sky-500/15 text-sky-500"
        />
        <KpiCard
          label="Conflicting Records"
          value={summary.conflicting_assets}
          sub="Multi-source discrepancies"
          icon={GitCompareArrows}
          accent="bg-red-500/15 text-red-500"
        />
        <KpiCard
          label="High-Priority Inspections"
          value={summary.high_priority_inspections}
          sub="Critical / High active queue"
          icon={ClipboardCheck}
          accent="bg-orange-500/15 text-orange-500"
        />
        <KpiCard
          label="Excavation Assessments"
          value={summary.recent_assessments_count}
          sub="Saved PostGIS screenings"
          icon={Pickaxe}
          accent="bg-violet-500/15 text-violet-500"
        />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Donut: Utility distribution */}
        <Card>
          <CardHeader>
            <CardTitle>Utility Layer Distribution</CardTitle>
          </CardHeader>
          <CardContent className="h-64 flex flex-col">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={summary.utility_distribution}
                  dataKey="count"
                  nameKey="name"
                  innerRadius={52}
                  outerRadius={82}
                  paddingAngle={2}
                >
                  {summary.utility_distribution.map((entry) => (
                    <Cell key={entry.code} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '8px',
                    fontSize: '12px',
                    color: '#f1f5f9',
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
            <div className="flex flex-wrap justify-center gap-x-3 gap-y-1 text-[10px]">
              {summary.utility_distribution.map((d) => (
                <span key={d.code} className="flex items-center gap-1 text-slate-600 dark:text-slate-300">
                  <span className="h-2 w-2 rounded-full" style={{ backgroundColor: d.color }} />
                  {d.name} ({d.count})
                </span>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Data quality bar chart */}
        <Card>
          <CardHeader>
            <CardTitle>Open Data Quality Issues</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary.quality_by_type.slice(0, 6)} layout="vertical" margin={{ left: 10, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.18)" />
                <XAxis type="number" tick={{ fontSize: 10 }} />
                <YAxis
                  dataKey="issue_type"
                  type="category"
                  width={110}
                  tick={{ fontSize: 10 }}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '8px',
                    fontSize: '12px',
                    color: '#f1f5f9',
                  }}
                />
                <Bar dataKey="count" fill="#06b6d4" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Verification status chart */}
        <Card>
          <CardHeader>
            <CardTitle>Verification Status Breakdown</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary.verification_breakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.18)" />
                <XAxis dataKey="status" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '8px',
                    fontSize: '12px',
                    color: '#f1f5f9',
                  }}
                />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                  {summary.verification_breakdown.map((entry) => (
                    <Cell key={entry.status} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Map preview + inspection summary & recent activity */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <Card className="xl:col-span-2">
          <CardHeader>
            <CardTitle>Infrastructure Map Preview</CardTitle>
            <Link to="/map" className="text-xs font-medium text-cyan-600 dark:text-cyan-400 hover:underline">
              Open Fullscreen GIS →
            </Link>
          </CardHeader>
          <CardContent className="p-3">
            <InfrastructureMapView
              features={mapFeatures}
              excavations={mapExcavations}
              heightClass="h-[340px]"
              compact
            />
          </CardContent>
        </Card>

        <div className="space-y-5">
          <Card>
            <CardHeader>
              <CardTitle>Inspection Priority Summary</CardTitle>
              <Link to="/inspection-priorities" className="text-xs text-cyan-500 hover:underline">
                Queue →
              </Link>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {summary.priority_summary.map((item) => {
                const barColors: Record<string, string> = {
                  Critical: 'bg-red-500',
                  High: 'bg-orange-500',
                  Medium: 'bg-amber-500',
                  Low: 'bg-emerald-500',
                }
                const max = Math.max(1, ...summary.priority_summary.map((x) => x.count))
                return (
                  <div key={item.category} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="text-slate-600 dark:text-slate-300">{item.category}</span>
                      <span className="font-mono font-semibold">{item.count}</span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                      <div
                        className={`h-full rounded-full ${barColors[item.category] || 'bg-cyan-500'}`}
                        style={{ width: `${(item.count / max) * 100}%` }}
                      />
                    </div>
                  </div>
                )
              })}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recent Activity</CardTitle>
              <Link to="/audit-logs" className="text-xs text-cyan-500 hover:underline">
                All logs →
              </Link>
            </CardHeader>
            <CardContent className="space-y-2.5 max-h-52 overflow-y-auto">
              {summary.recent_activity.map((ev) => (
                <div
                  key={ev.id}
                  className="flex items-start justify-between gap-2 text-xs border-b border-slate-100 dark:border-slate-800/70 pb-2 last:border-0"
                >
                  <div>
                    <div className="font-medium text-slate-800 dark:text-slate-200">
                      {ev.action.replace(/_/g, ' ')}
                    </div>
                    <div className="text-[10px] font-mono text-slate-400">
                      {ev.entity_id} · {ev.user_email}
                    </div>
                  </div>
                  <div className="text-[10px] text-slate-400 whitespace-nowrap">
                    {formatDateTime(ev.created_at)}
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
