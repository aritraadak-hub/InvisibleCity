import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Download, FileText } from 'lucide-react'
import { api, triggerBrowserDownload } from '@/services/api'
import { useAuth } from '@/hooks/useAuth'
import { Button, Card, CardContent, CardHeader, CardTitle, Select } from '@/components/ui'
import { formatDateTime } from '@/lib/utils'

const REPORT_CARDS = [
  {
    type: 'excavation_screening',
    title: 'Excavation Screening Report',
    desc: 'Spatial conflicts, nearby buffer utilities, distances, and mandatory safety warnings.',
  },
  {
    type: 'data_quality',
    title: 'Data Quality Audit Report',
    desc: 'Open and resolved validation findings, severities, and recommended corrective actions.',
  },
  {
    type: 'utility_inventory',
    title: 'Utility Asset Inventory Report',
    desc: 'Full register of underground utility records, materials, depths, and verification status.',
  },
  {
    type: 'inspection_priority',
    title: 'Inspection Priority Queue Report',
    desc: 'Deterministic heuristic scores, contributing factors, and verification actions.',
  },
]

export function ReportsPage() {
  const [selectedAssessmentId, setSelectedAssessmentId] = useState<string>('')
  const [busyKey, setBusyKey] = useState<string | null>(null)
  const { hasPermission } = useAuth()
  const qc = useQueryClient()

  const { data: reports } = useQuery({ queryKey: ['reports'], queryFn: api.getReports })
  const { data: assessments } = useQuery({
    queryKey: ['excavation-assessments'],
    queryFn: api.getAssessments,
  })

  const generate = async (type: string, format: 'pdf' | 'csv') => {
    setBusyKey(`${type}-${format}`)
    try {
      const { blob, filename } = await api.generateReport({
        report_type: type,
        format,
        assessment_id:
          type === 'excavation_screening' && selectedAssessmentId
            ? Number(selectedAssessmentId)
            : undefined,
      })
      triggerBrowserDownload(blob, filename)
      qc.invalidateQueries({ queryKey: ['reports'] })
    } finally {
      setBusyKey(null)
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold tracking-tight">Reports &amp; Exports</h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Generate PDF and CSV reports including data sources, methodology, and safety disclaimers
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {REPORT_CARDS.map((rc) => (
          <Card key={rc.type}>
            <CardContent className="p-5 flex flex-col justify-between gap-4 h-full">
              <div>
                <div className="flex items-center gap-2 mb-1.5">
                  <FileText className="h-4 w-4 text-cyan-500" />
                  <h3 className="text-sm font-semibold">{rc.title}</h3>
                </div>
                <p className="text-xs text-slate-500 dark:text-slate-400">{rc.desc}</p>
                {rc.type === 'excavation_screening' && assessments && assessments.length > 0 && (
                  <Select
                    className="mt-3 w-full h-8 text-xs"
                    value={selectedAssessmentId}
                    onChange={(e) => setSelectedAssessmentId(e.target.value)}
                  >
                    <option value="">Latest Assessment</option>
                    {assessments.map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.assessment_uid} — {a.name}
                      </option>
                    ))}
                  </Select>
                )}
              </div>
              {hasPermission('reports:generate') && (
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    disabled={busyKey === `${rc.type}-pdf`}
                    onClick={() => generate(rc.type, 'pdf')}
                  >
                    <Download className="h-3.5 w-3.5" />
                    Export PDF
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={busyKey === `${rc.type}-csv`}
                    onClick={() => generate(rc.type, 'csv')}
                  >
                    <Download className="h-3.5 w-3.5" />
                    Export CSV
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      <Card className="overflow-hidden">
        <CardHeader>
          <CardTitle>Generated Report Archive</CardTitle>
        </CardHeader>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="bg-slate-100 dark:bg-slate-900 text-slate-500 uppercase text-[10px]">
              <tr>
                <th className="px-4 py-3 text-left">Report ID</th>
                <th className="px-4 py-3 text-left">Title</th>
                <th className="px-4 py-3 text-left">Type</th>
                <th className="px-4 py-3 text-left">Format</th>
                <th className="px-4 py-3 text-left">Generated</th>
                <th className="px-4 py-3 text-right">Download</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {!reports?.length ? (
                <tr>
                  <td colSpan={6} className="px-4 py-6 text-center text-slate-400">
                    No reports generated yet.
                  </td>
                </tr>
              ) : (
                reports.map((r) => (
                  <tr key={r.id}>
                    <td className="px-4 py-3 font-mono text-cyan-500">{r.report_uid}</td>
                    <td className="px-4 py-3">{r.title}</td>
                    <td className="px-4 py-3">{r.report_type.replace(/_/g, ' ')}</td>
                    <td className="px-4 py-3 uppercase font-mono">{r.format}</td>
                    <td className="px-4 py-3 text-slate-400">{formatDateTime(r.created_at)}</td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={async () => {
                          const { blob, filename } = await api.redownloadReport(r.id)
                          triggerBrowserDownload(blob, filename)
                        }}
                      >
                        <Download className="h-3.5 w-3.5" />
                      </Button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
