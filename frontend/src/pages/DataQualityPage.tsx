import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CheckCircle2, RefreshCw, Search } from 'lucide-react'
import { api } from '@/services/api'
import { useAuth } from '@/hooks/useAuth'
import { Button, Card, CardContent, Input, Modal, Select, Textarea } from '@/components/ui'
import { SeverityBadge } from '@/components/StatusBadges'
import type { DataQualityIssue } from '@/types'

export function DataQualityPage() {
  const [severity, setSeverity] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')
  const [issueType, setIssueType] = useState('all')
  const [search, setSearch] = useState('')
  const [activeIssue, setActiveIssue] = useState<DataQualityIssue | null>(null)
  const [notes, setNotes] = useState('')
  const [newStatus, setNewStatus] = useState('Resolved')
  const [scanMsg, setScanMsg] = useState<string | null>(null)

  const { hasPermission } = useAuth()
  const qc = useQueryClient()

  const { data: issues, isLoading } = useQuery({
    queryKey: ['quality-issues', severity, statusFilter, issueType, search],
    queryFn: () =>
      api.getQualityIssues({
        severity,
        status_filter: statusFilter,
        issue_type: issueType,
        search,
      }),
  })

  const scanMutation = useMutation({
    mutationFn: api.runQualityScan,
    onSuccess: (res) => {
      setScanMsg(
        `Scan complete: ${res.assets_scanned} assets checked, ${res.issues_detected} issues detected (+${res.new_issues_created} new).`
      )
      qc.invalidateQueries({ queryKey: ['quality-issues'] })
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] })
    },
  })

  const resolveMutation = useMutation({
    mutationFn: () =>
      api.updateQualityIssue(activeIssue!.id, {
        resolution_status: newStatus,
        resolution_notes: notes,
      }),
    onSuccess: () => {
      setActiveIssue(null)
      qc.invalidateQueries({ queryKey: ['quality-issues'] })
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] })
    },
  })

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight">Data Quality Engine</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Automated checks for missing fields, duplicates, invalid geometry, CRS errors, staleness &amp; provenance
          </p>
        </div>
        {hasPermission('quality:scan') && (
          <Button onClick={() => scanMutation.mutate()} disabled={scanMutation.isPending}>
            <RefreshCw className={`h-4 w-4 ${scanMutation.isPending ? 'animate-spin' : ''}`} />
            Run Quality Scan
          </Button>
        )}
      </div>

      {scanMsg && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-700 dark:text-emerald-300">
          {scanMsg}
        </div>
      )}

      <Card>
        <CardContent className="p-3 flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px] max-w-xs">
            <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search issue ID, asset ID..."
              className="pl-8 h-8 text-xs"
            />
          </div>
          <Select value={severity} onChange={(e) => setSeverity(e.target.value)} className="h-8 text-xs">
            <option value="all">All Severities</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </Select>
          <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="h-8 text-xs">
            <option value="all">All Statuses</option>
            <option value="Open">Open</option>
            <option value="In Review">In Review</option>
            <option value="Resolved">Resolved</option>
            <option value="Ignored">Ignored</option>
          </Select>
          <Select value={issueType} onChange={(e) => setIssueType(e.target.value)} className="h-8 text-xs">
            <option value="all">All Issue Types</option>
            <option value="missing_mandatory_field">Missing Mandatory Field</option>
            <option value="duplicate_asset_id">Duplicate Asset ID</option>
            <option value="invalid_geometry">Invalid Geometry</option>
            <option value="empty_geometry">Empty Geometry</option>
            <option value="missing_crs">Missing CRS</option>
            <option value="incorrect_crs">Incorrect CRS</option>
            <option value="stale_record">Stale Record</option>
            <option value="missing_provenance">Missing Provenance</option>
            <option value="inconsistent_attributes">Inconsistent Attributes</option>
          </Select>
        </CardContent>
      </Card>

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="bg-slate-100 dark:bg-slate-900/90 text-slate-600 dark:text-slate-400 uppercase tracking-wider text-[10px]">
              <tr>
                <th className="px-4 py-3 text-left">Issue ID</th>
                <th className="px-4 py-3 text-left">Asset Ref</th>
                <th className="px-4 py-3 text-left">Type</th>
                <th className="px-4 py-3 text-left">Severity</th>
                <th className="px-4 py-3 text-left">Explanation</th>
                <th className="px-4 py-3 text-left">Status</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-400">
                    Loading validation issues...
                  </td>
                </tr>
              ) : issues?.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-400">
                    No issues match the selected filters.
                  </td>
                </tr>
              ) : (
                issues?.map((i) => (
                  <tr key={i.id} className="hover:bg-slate-50 dark:hover:bg-slate-900/40">
                    <td className="px-4 py-3 font-mono text-cyan-600 dark:text-cyan-400 whitespace-nowrap">
                      {i.issue_uid}
                    </td>
                    <td className="px-4 py-3 font-mono whitespace-nowrap">{i.asset_uid_ref}</td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      {i.issue_type.replace(/_/g, ' ')}
                    </td>
                    <td className="px-4 py-3">
                      <SeverityBadge severity={i.severity} />
                    </td>
                    <td className="px-4 py-3 max-w-md text-slate-600 dark:text-slate-300">
                      <div>{i.explanation}</div>
                      <div className="text-[10px] text-slate-400 mt-0.5">
                        Action: {i.recommended_action}
                      </div>
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">{i.resolution_status}</td>
                    <td className="px-4 py-3 text-right">
                      {hasPermission('quality:resolve') && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => {
                            setActiveIssue(i)
                            setNewStatus(i.resolution_status === 'Open' ? 'Resolved' : i.resolution_status)
                            setNotes(i.resolution_notes || '')
                          }}
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Review
                        </Button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>

      <Modal
        open={Boolean(activeIssue)}
        onClose={() => setActiveIssue(null)}
        title={`Inspect Issue — ${activeIssue?.issue_uid}`}
      >
        {activeIssue && (
          <div className="space-y-4 text-xs">
            <div className="space-y-1">
              <div className="text-slate-500">Asset Reference: <strong className="font-mono text-slate-900 dark:text-white">{activeIssue.asset_uid_ref}</strong></div>
              <div className="text-slate-500">Explanation: <span className="text-slate-800 dark:text-slate-200">{activeIssue.explanation}</span></div>
              <div className="text-slate-500">Recommended Action: <span className="text-cyan-600 dark:text-cyan-400">{activeIssue.recommended_action}</span></div>
            </div>
            <div>
              <label className="block font-medium mb-1">Resolution Status</label>
              <Select className="w-full" value={newStatus} onChange={(e) => setNewStatus(e.target.value)}>
                <option value="Open">Open</option>
                <option value="In Review">In Review</option>
                <option value="Resolved">Resolved</option>
                <option value="Ignored">Ignored</option>
              </Select>
            </div>
            <div>
              <label className="block font-medium mb-1">Resolution Notes</label>
              <Textarea
                rows={3}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Document field verification or correction performed..."
              />
            </div>
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setActiveIssue(null)}>
                Cancel
              </Button>
              <Button onClick={() => resolveMutation.mutate()} disabled={resolveMutation.isPending}>
                Update Issue
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}
