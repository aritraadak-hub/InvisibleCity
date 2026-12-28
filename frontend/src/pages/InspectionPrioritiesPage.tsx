import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Info, Settings2 } from 'lucide-react'
import { api } from '@/services/api'
import { useAuth } from '@/hooks/useAuth'
import { Button, Card, CardContent, CardHeader, CardTitle, Input, Modal, Select } from '@/components/ui'
import { PriorityBadge, VerificationBadge } from '@/components/StatusBadges'

export function InspectionPrioritiesPage() {
  const [tab, setTab] = useState<'scores' | 'tasks'>('scores')
  const [categoryFilter, setCategoryFilter] = useState('all')
  const [weightsOpen, setWeightsOpen] = useState(false)
  const [draftWeights, setDraftWeights] = useState<Record<string, number>>({})
  const [staleYears, setStaleYears] = useState(5)

  const { hasPermission } = useAuth()
  const qc = useQueryClient()

  const { data: config } = useQuery({
    queryKey: ['scoring-config'],
    queryFn: api.getScoringConfig,
  })
  const { data: scores } = useQuery({
    queryKey: ['priority-scores', categoryFilter],
    queryFn: () => api.getPriorityScores(categoryFilter),
  })
  const { data: tasks } = useQuery({
    queryKey: ['inspection-tasks'],
    queryFn: () => api.getInspectionTasks(),
  })

  const saveConfig = useMutation({
    mutationFn: () =>
      api.updateScoringConfig({ weights: draftWeights, stale_threshold_years: staleYears }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['scoring-config'] })
      qc.invalidateQueries({ queryKey: ['priority-scores'] })
      setWeightsOpen(false)
    },
  })

  const updateTask = useMutation({
    mutationFn: ({ id, status }: { id: number; status: string }) =>
      api.updateInspectionTask(id, { status }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['inspection-tasks'] })
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] })
    },
  })

  const openWeights = () => {
    setDraftWeights({ ...(config?.weights || {}) })
    setStaleYears(config?.stale_threshold_years || 5)
    setWeightsOpen(true)
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight">Inspection Priority Engine</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Explainable deterministic scoring for prioritizing field verification and utility locating
          </p>
        </div>
        {hasPermission('priorities:configure') && (
          <Button variant="outline" size="sm" onClick={openWeights}>
            <Settings2 className="h-4 w-4" />
            Configure Weights
          </Button>
        )}
      </div>

      <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-3 flex items-start gap-2.5 text-xs text-cyan-900 dark:text-cyan-200">
        <Info className="h-4 w-4 shrink-0 mt-0.5 text-cyan-500" />
        <span>
          <strong>Heuristic Index Notice:</strong> Priority scores (0–100) reflect record uncertainty,
          quality issues, age, conflicts, missing depth, criticality, and excavation proximity. They
          are <strong>not</strong> validated physical risk predictions.
        </span>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <Button
          size="sm"
          variant={tab === 'scores' ? 'primary' : 'outline'}
          onClick={() => setTab('scores')}
        >
          Live Asset Priority Ranking
        </Button>
        <Button
          size="sm"
          variant={tab === 'tasks' ? 'primary' : 'outline'}
          onClick={() => setTab('tasks')}
        >
          Inspection Task Queue ({tasks?.length ?? 0})
        </Button>

        {tab === 'scores' && (
          <Select
            className="h-8 text-xs ml-auto"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
          >
            <option value="all">All Categories</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </Select>
        )}
      </div>

      {tab === 'scores' ? (
        <div className="grid grid-cols-1 gap-3">
          {scores?.slice(0, 30).map((item) => (
            <Card key={item.asset_id}>
              <CardContent className="p-4 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-mono text-xs text-cyan-600 dark:text-cyan-400 mr-2">
                      {item.asset_uid}
                    </span>
                    <span className="text-sm font-semibold">{item.asset_name}</span>
                    <span className="text-[11px] text-slate-400 ml-2">
                      {item.utility_type} · {item.ward_zone || '—'}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <VerificationBadge status={item.verification_status} />
                    <PriorityBadge category={item.priority_category} score={item.priority_score} />
                  </div>
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2 text-[10px]">
                  {item.contributing_factors.map((f) => (
                    <div
                      key={f.factor}
                      title={f.reason}
                      className="rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50 p-2"
                    >
                      <div className="text-slate-500 truncate">{f.factor}</div>
                      <div className="font-mono font-semibold text-xs mt-0.5">
                        {f.score.toFixed(1)}{' '}
                        <span className="text-slate-400 font-normal">/ {f.max_weight}</span>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="text-[11px] text-slate-500 dark:text-slate-400">
                  <strong>Recommended:</strong> {item.recommended_actions.join(' · ')}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="bg-slate-100 dark:bg-slate-900 text-slate-500 uppercase text-[10px]">
                <tr>
                  <th className="px-4 py-3 text-left">Task ID</th>
                  <th className="px-4 py-3 text-left">Title</th>
                  <th className="px-4 py-3 text-left">Asset</th>
                  <th className="px-4 py-3 text-left">Priority</th>
                  <th className="px-4 py-3 text-left">Assigned</th>
                  <th className="px-4 py-3 text-left">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {tasks?.map((t) => (
                  <tr key={t.id}>
                    <td className="px-4 py-3 font-mono text-cyan-500">{t.task_uid}</td>
                    <td className="px-4 py-3 font-medium">{t.title}</td>
                    <td className="px-4 py-3 font-mono">{t.asset_uid_ref || '—'}</td>
                    <td className="px-4 py-3">
                      <PriorityBadge category={t.priority_category} score={t.priority_score} />
                    </td>
                    <td className="px-4 py-3 text-slate-400">{t.assigned_to_email || 'Unassigned'}</td>
                    <td className="px-4 py-3">
                      {hasPermission('priorities:write') ? (
                        <Select
                          className="h-7 text-[11px]"
                          value={t.status}
                          onChange={(e) => updateTask.mutate({ id: t.id, status: e.target.value })}
                        >
                          <option value="Pending">Pending</option>
                          <option value="Assigned">Assigned</option>
                          <option value="In Progress">In Progress</option>
                          <option value="Completed">Completed</option>
                        </Select>
                      ) : (
                        t.status
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <Modal open={weightsOpen} onClose={() => setWeightsOpen(false)} title="Configure Heuristic Scoring Weights">
        <div className="space-y-3 text-xs">
          <p className="text-slate-400">
            Weights are automatically normalized to sum to 100 when saved.
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {Object.entries(draftWeights).map(([k, val]) => (
              <div key={k}>
                <label className="block capitalize font-medium mb-1">{k.replace(/_/g, ' ')}</label>
                <Input
                  type="number"
                  min={0}
                  step={1}
                  value={val}
                  onChange={(e) =>
                    setDraftWeights({ ...draftWeights, [k]: Number(e.target.value) || 0 })
                  }
                />
              </div>
            ))}
            <div>
              <label className="block font-medium mb-1">Stale Record Threshold (Years)</label>
              <Input
                type="number"
                min={1}
                max={50}
                value={staleYears}
                onChange={(e) => setStaleYears(Number(e.target.value) || 5)}
              />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="outline" onClick={() => setWeightsOpen(false)}>
              Cancel
            </Button>
            <Button onClick={() => saveConfig.mutate()} disabled={saveConfig.isPending}>
              Save Weights
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
