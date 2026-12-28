import { useQuery } from '@tanstack/react-query'
import { AlertTriangle, ShieldAlert } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from '@/services/api'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui'
import { VerificationBadge } from '@/components/StatusBadges'
import { UNCERTAINTY_COLORS } from '@/lib/utils'

export function UncertaintyPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['uncertainty-summary'],
    queryFn: api.getUncertaintySummary,
  })

  if (isLoading || !data) {
    return <div className="text-sm text-slate-400 animate-pulse">Loading uncertainty intelligence...</div>
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold tracking-tight">Uncertainty &amp; Evidence Intelligence</h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Distinguishing verified survey evidence from approximate, conflicting, unverified, and unknown records
        </p>
      </div>

      <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 flex items-center gap-2 text-xs text-amber-800 dark:text-amber-300">
        <ShieldAlert className="h-4 w-4 shrink-0" />
        <span>{data.guidance}</span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
        {data.statuses.map((s) => (
          <Card key={s.status}>
            <CardContent className="p-4 space-y-2">
              <div className="flex items-center justify-between">
                <VerificationBadge status={s.status} />
                <span className="font-mono text-xs text-slate-400">{s.percentage}%</span>
              </div>
              <div className="text-2xl font-bold font-mono">{s.count}</div>
              <div className="text-[10px] font-mono text-slate-500">
                Avg confidence: {s.avg_confidence}%
              </div>
              <p className="text-[11px] text-slate-500 dark:text-slate-400 leading-snug">
                {s.explanation}
              </p>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Uncertainty Distribution by Utility Category</CardTitle>
        </CardHeader>
        <CardContent className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data.utility_uncertainty_matrix}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.18)" />
              <XAxis dataKey="utility" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0f172a',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  fontSize: '12px',
                  color: '#f1f5f9',
                }}
              />
              <Legend wrapperStyle={{ fontSize: '11px' }} />
              {Object.entries(UNCERTAINTY_COLORS).map(([status, color]) => (
                <Bar key={status} dataKey={status} stackId="a" fill={color} />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-red-500" />
            Conflicting Source Records ({data.conflicting_records.length})
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3 max-h-[420px] overflow-y-auto">
          {data.conflicting_records.map((rec) => (
            <div
              key={rec.id}
              className="rounded-lg border border-red-500/20 bg-red-500/5 p-3 text-xs space-y-2"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono font-semibold text-red-600 dark:text-red-400">
                    {rec.asset_uid}
                  </span>{' '}
                  — <span className="font-medium">{rec.name}</span>
                </div>
                <span className="font-mono text-[11px] text-slate-400">
                  {rec.utility_type} · {rec.ward_zone || '—'} · Confidence {rec.confidence_score ?? '—'}%
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {rec.evidence_summaries.map((ev, idx) => (
                  <div
                    key={idx}
                    className="rounded border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/60 p-2 text-[11px]"
                  >
                    <div className="flex justify-between font-medium">
                      <span>{ev.evidence_type}</span>
                      <span className="font-mono text-slate-400">
                        {ev.reported_depth_m != null ? `${ev.reported_depth_m} m` : 'Depth missing'}
                      </span>
                    </div>
                    <p className="text-slate-500 dark:text-slate-400 mt-1">{ev.summary}</p>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  )
}
