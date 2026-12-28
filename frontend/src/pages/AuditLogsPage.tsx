import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Search, ShieldCheck } from 'lucide-react'
import { api } from '@/services/api'
import { useAuth } from '@/hooks/useAuth'
import { Card, CardContent, Input, Select } from '@/components/ui'
import { formatDateTime } from '@/lib/utils'

export function AuditLogsPage() {
  const [action, setAction] = useState('all')
  const [search, setSearch] = useState('')
  const { hasPermission } = useAuth()
  const canRead = hasPermission('audit:read')

  const { data: logs } = useQuery({
    queryKey: ['audit-logs', action, search],
    queryFn: () => api.getAuditLogs(action, search),
    enabled: canRead,
  })

  if (!canRead) {
    return (
      <Card>
        <CardContent className="p-8 text-center text-xs text-slate-400 flex flex-col items-center gap-2">
          <ShieldCheck className="h-6 w-6 text-slate-500" />
          Administrator role required to view immutable system audit logs.
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold tracking-tight">Audit Logs</h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Traceability log for asset mutations, imports, issue resolutions, excavation assessments &amp; reports
        </p>
      </div>

      <Card>
        <CardContent className="p-3 flex flex-wrap gap-3">
          <div className="relative flex-1 min-w-[200px] max-w-xs">
            <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search user email, entity ID..."
              className="pl-8 h-8 text-xs"
            />
          </div>
          <Select value={action} onChange={(e) => setAction(e.target.value)} className="h-8 text-xs">
            <option value="all">All Actions</option>
            <option value="asset_created">Asset Created</option>
            <option value="asset_updated">Asset Updated</option>
            <option value="asset_deleted">Asset Deleted</option>
            <option value="data_imported">Data Imported</option>
            <option value="issue_resolved">Issue Resolved</option>
            <option value="excavation_assessed">Excavation Assessed</option>
            <option value="report_generated">Report Generated</option>
            <option value="quality_scan">Quality Scan</option>
            <option value="user_login">User Login</option>
          </Select>
        </CardContent>
      </Card>

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="bg-slate-100 dark:bg-slate-900 text-slate-500 uppercase text-[10px]">
              <tr>
                <th className="px-4 py-3 text-left">Timestamp</th>
                <th className="px-4 py-3 text-left">Actor</th>
                <th className="px-4 py-3 text-left">Action</th>
                <th className="px-4 py-3 text-left">Entity</th>
                <th className="px-4 py-3 text-left">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {logs?.map((ev) => (
                <tr key={ev.id}>
                  <td className="px-4 py-3 font-mono text-[11px] whitespace-nowrap text-slate-400">
                    {formatDateTime(ev.created_at)}
                  </td>
                  <td className="px-4 py-3">{ev.user_email}</td>
                  <td className="px-4 py-3 font-mono text-cyan-500">{ev.action}</td>
                  <td className="px-4 py-3 font-mono">
                    {ev.entity_type} · {ev.entity_id}
                  </td>
                  <td className="px-4 py-3 font-mono text-[10px] text-slate-400 max-w-md truncate">
                    {JSON.stringify(ev.details)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
