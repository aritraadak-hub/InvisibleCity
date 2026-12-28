import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Database, Upload } from 'lucide-react'
import { api } from '@/services/api'
import { useAuth } from '@/hooks/useAuth'
import { Button, Card, CardContent, CardHeader, CardTitle, Input, Select } from '@/components/ui'
import { formatDate } from '@/lib/utils'

const TARGET_FIELDS = [
  'asset_uid',
  'name',
  'utility_type',
  'material',
  'diameter_mm',
  'recorded_depth_m',
  'installation_year',
  'verification_status',
  'ward_zone',
]

export function DataSourcesPage() {
  const { hasPermission } = useAuth()
  const qc = useQueryClient()
  const { data: sources } = useQuery({ queryKey: ['sources'], queryFn: api.getDataSources })
  const { data: history } = useQuery({ queryKey: ['import-history'], queryFn: api.getImportHistory })

  // 7-step Import Wizard state
  const [step, setStep] = useState(1)
  const [file, setFile] = useState<File | null>(null)
  const [fileFormat, setFileFormat] = useState<'geojson' | 'csv_coords' | 'csv_wkt'>('geojson')
  const [preview, setPreview] = useState<{
    columns: string[]
    total_rows: number
    detected_crs: string | null
    sample_rows: Record<string, unknown>[]
    crs_warning: string | null
  } | null>(null)
  const [fieldMapping, setFieldMapping] = useState<Record<string, string>>({})
  const [declaredCrs, setDeclaredCrs] = useState('')
  const [sourceId, setSourceId] = useState('')
  const [validationResult, setValidationResult] = useState<{
    total_rows: number
    imported_rows: number
    rejected_rows: number
    errors: { row: number; asset_uid: string; errors: string[] }[]
  } | null>(null)
  const [finalResult, setFinalResult] = useState<{
    job_uid: string
    imported_rows: number
    rejected_rows: number
    errors: { row: number; asset_uid: string; errors: string[] }[]
  } | null>(null)
  const [wizardError, setWizardError] = useState<string | null>(null)

  const previewMutation = useMutation({
    mutationFn: () => {
      if (!file) throw new Error('Select a file first.')
      return api.previewImport(file, fileFormat)
    },
    onSuccess: (res) => {
      setWizardError(null)
      setPreview(res)
      const autoMap: Record<string, string> = {}
      for (const f of TARGET_FIELDS) {
        const hit = res.columns.find((c) => c.toLowerCase() === f.toLowerCase())
        if (hit) autoMap[f] = hit
      }
      if (fileFormat === 'csv_coords') {
        autoMap.lon = res.columns.find((c) => /lon|lng|x/i.test(c)) || ''
        autoMap.lat = res.columns.find((c) => /lat|y/i.test(c)) || ''
      }
      if (fileFormat === 'csv_wkt') {
        autoMap.wkt = res.columns.find((c) => /wkt|geom/i.test(c)) || ''
      }
      setFieldMapping(autoMap)
      if (res.detected_crs && res.detected_crs.toUpperCase().includes('4326')) {
        setDeclaredCrs('EPSG:4326')
      }
      setStep(2)
    },
    onError: (e) => setWizardError((e as Error).message),
  })

  const validateMutation = useMutation({
    mutationFn: () =>
      api.executeImport(
        file!,
        fileFormat,
        declaredCrs,
        fieldMapping,
        sourceId ? Number(sourceId) : null,
        true
      ),
    onSuccess: (res) => {
      setWizardError(null)
      setValidationResult(res)
      setStep(6)
    },
    onError: (e) => setWizardError((e as Error).message),
  })

  const importMutation = useMutation({
    mutationFn: () =>
      api.executeImport(
        file!,
        fileFormat,
        declaredCrs,
        fieldMapping,
        sourceId ? Number(sourceId) : null,
        false
      ),
    onSuccess: (res) => {
      setWizardError(null)
      setFinalResult(res)
      setStep(7)
      qc.invalidateQueries({ queryKey: ['assets'] })
      qc.invalidateQueries({ queryKey: ['sources'] })
      qc.invalidateQueries({ queryKey: ['import-history'] })
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] })
    },
    onError: (e) => setWizardError((e as Error).message),
  })

  const resetWizard = () => {
    setStep(1)
    setFile(null)
    setPreview(null)
    setDeclaredCrs('')
    setValidationResult(null)
    setFinalResult(null)
    setWizardError(null)
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold tracking-tight">Data Sources &amp; Spatial Import Wizard</h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Registered provenance repositories and multi-step GeoJSON / CSV ingestion (explicit CRS required)
        </p>
      </div>

      {/* Sources registry */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {sources?.map((s) => (
          <Card key={s.id}>
            <CardContent className="p-4 space-y-2 text-xs">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="font-mono text-[10px] text-cyan-500">{s.code}</div>
                  <h3 className="font-semibold text-sm">{s.name}</h3>
                </div>
                <Database className="h-4 w-4 text-slate-400 shrink-0" />
              </div>
              <div className="text-slate-500 dark:text-slate-400">
                {s.source_type} · {s.provider}
              </div>
              <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] font-mono pt-1 border-t border-slate-100 dark:border-slate-800">
                <span>Assets: {s.asset_count}</span>
                <span className={s.open_issue_count > 0 ? 'text-amber-500' : ''}>
                  Issues: {s.open_issue_count}
                </span>
                <span>CRS: {s.crs_code || 'Missing'}</span>
                <span>Survey: {formatDate(s.survey_date)}</span>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* 7-Step Import Wizard */}
      {hasPermission('imports:execute') && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Upload className="h-4 w-4 text-cyan-500" />
              Data Import Wizard (Step {step} of 7)
            </CardTitle>
            {step > 1 && (
              <Button size="sm" variant="outline" onClick={resetWizard}>
                Start Over
              </Button>
            )}
          </CardHeader>
          <CardContent className="space-y-4 text-xs">
            <div className="flex flex-wrap gap-1.5 text-[10px] font-mono">
              {['1. File', '2. Preview', '3. Mapping', '4. CRS', '5. Validate', '6. Confirm', '7. Results'].map(
                (label, idx) => (
                  <span
                    key={label}
                    className={`rounded-full px-2.5 py-0.5 border ${
                      step === idx + 1
                        ? 'bg-cyan-500/15 border-cyan-500/40 text-cyan-500 font-semibold'
                        : step > idx + 1
                        ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-500'
                        : 'border-slate-200 dark:border-slate-800 text-slate-400'
                    }`}
                  >
                    {label}
                  </span>
                )
              )}
            </div>

            {wizardError && (
              <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-red-400">
                {wizardError}
              </div>
            )}

            {step === 1 && (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
                <div>
                  <label className="block font-medium mb-1">File Format</label>
                  <Select
                    className="w-full"
                    value={fileFormat}
                    onChange={(e) => setFileFormat(e.target.value as 'geojson' | 'csv_coords' | 'csv_wkt')}
                  >
                    <option value="geojson">GeoJSON (FeatureCollection / Feature)</option>
                    <option value="csv_coords">CSV with Lon/Lat Coordinates</option>
                    <option value="csv_wkt">CSV with WKT Geometry</option>
                  </Select>
                </div>
                <div>
                  <label className="block font-medium mb-1">Upload File</label>
                  <Input
                    type="file"
                    accept=".geojson,.json,.csv"
                    onChange={(e) => setFile(e.target.files?.[0] || null)}
                  />
                </div>
                <Button disabled={!file || previewMutation.isPending} onClick={() => previewMutation.mutate()}>
                  {previewMutation.isPending ? 'Inspecting...' : 'Parse & Preview →'}
                </Button>
              </div>
            )}

            {step === 2 && preview && (
              <div className="space-y-3">
                <p>
                  Detected <strong>{preview.total_rows}</strong> row(s) and{' '}
                  <strong>{preview.columns.length}</strong> attribute column(s).
                </p>
                {preview.crs_warning && (
                  <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-2.5 text-amber-400">
                    {preview.crs_warning}
                  </div>
                )}
                <div className="overflow-x-auto max-h-56 border border-slate-200 dark:border-slate-800 rounded-lg">
                  <table className="w-full text-[11px] font-mono">
                    <thead className="bg-slate-100 dark:bg-slate-900">
                      <tr>
                        {preview.columns.slice(0, 7).map((c) => (
                          <th key={c} className="px-2 py-1.5 text-left">
                            {c}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {preview.sample_rows.slice(0, 5).map((r, i) => (
                        <tr key={i} className="border-t border-slate-100 dark:border-slate-800">
                          {preview.columns.slice(0, 7).map((c) => (
                            <td key={c} className="px-2 py-1.5 truncate max-w-[160px]">
                              {String(r[c] ?? '')}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <Button onClick={() => setStep(3)}>Proceed to Field Mapping →</Button>
              </div>
            )}

            {step === 3 && preview && (
              <div className="space-y-3">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  {[
                    ...TARGET_FIELDS,
                    ...(fileFormat === 'csv_coords' ? ['lon', 'lat'] : []),
                    ...(fileFormat === 'csv_wkt' ? ['wkt'] : []),
                  ].map((field) => (
                    <div key={field}>
                      <label className="block font-medium mb-1 font-mono text-[11px]">{field}</label>
                      <Select
                        className="w-full text-xs"
                        value={fieldMapping[field] || ''}
                        onChange={(e) => setFieldMapping({ ...fieldMapping, [field]: e.target.value })}
                      >
                        <option value="">-- unmapped --</option>
                        {preview.columns.map((c) => (
                          <option key={c} value={c}>
                            {c}
                          </option>
                        ))}
                      </Select>
                    </div>
                  ))}
                </div>
                <Button onClick={() => setStep(4)}>Next: Coordinate System →</Button>
              </div>
            )}

            {step === 4 && (
              <div className="space-y-3 max-w-md">
                <label className="block font-medium">
                  Explicitly Declare Coordinate Reference System (CRS)
                </label>
                <Select
                  className="w-full"
                  value={declaredCrs}
                  onChange={(e) => setDeclaredCrs(e.target.value)}
                >
                  <option value="">Select CRS (required — no silent default)</option>
                  <option value="EPSG:4326">EPSG:4326 — WGS 84 (Lat/Lon)</option>
                  <option value="EPSG:32643">EPSG:32643 — WGS 84 / UTM Zone 43N</option>
                  <option value="EPSG:32644">EPSG:32644 — WGS 84 / UTM Zone 44N</option>
                  <option value="EPSG:7755">EPSG:7755 — WGS 84 / India NSF LCC</option>
                </Select>
                <label className="block font-medium">Link to Data Source (Optional)</label>
                <Select
                  className="w-full"
                  value={sourceId}
                  onChange={(e) => setSourceId(e.target.value)}
                >
                  <option value="">None</option>
                  {sources?.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </Select>
                <Button disabled={!declaredCrs} onClick={() => setStep(5)}>
                  Continue to Validation →
                </Button>
              </div>
            )}

            {step === 5 && (
              <div className="space-y-3">
                <p>
                  Ready to dry-run validate <strong>{file?.name}</strong> using CRS{' '}
                  <code className="font-mono text-cyan-500">{declaredCrs}</code>.
                </p>
                <Button onClick={() => validateMutation.mutate()} disabled={validateMutation.isPending}>
                  {validateMutation.isPending ? 'Validating...' : 'Run Validation Check'}
                </Button>
              </div>
            )}

            {step === 6 && validationResult && (
              <div className="space-y-3">
                <div className="grid grid-cols-3 gap-3 font-mono">
                  <div className="rounded-lg border border-slate-200 dark:border-slate-800 p-3">
                    Total Rows: <strong>{validationResult.total_rows}</strong>
                  </div>
                  <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-emerald-400">
                    Valid: <strong>{validationResult.imported_rows}</strong>
                  </div>
                  <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-red-400">
                    Rejected: <strong>{validationResult.rejected_rows}</strong>
                  </div>
                </div>
                {validationResult.errors.length > 0 && (
                  <div className="max-h-40 overflow-y-auto rounded-lg border border-red-500/25 p-2 text-[11px] font-mono text-red-400">
                    {validationResult.errors.map((err, i) => (
                      <div key={i}>
                        Row {err.row} ({err.asset_uid}): {err.errors.join('; ')}
                      </div>
                    ))}
                  </div>
                )}
                <Button
                  disabled={validationResult.imported_rows === 0 || importMutation.isPending}
                  onClick={() => importMutation.mutate()}
                >
                  {importMutation.isPending
                    ? 'Importing into PostgreSQL...'
                    : `Confirm & Import ${validationResult.imported_rows} Valid Record(s)`}
                </Button>
              </div>
            )}

            {step === 7 && finalResult && (
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 space-y-1 text-emerald-300">
                <div className="font-semibold">Import Job {finalResult.job_uid} Complete</div>
                <div>
                  Imported {finalResult.imported_rows} record(s); rejected {finalResult.rejected_rows}.
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Import history */}
      {history && history.length > 0 && (
        <Card className="overflow-hidden">
          <CardHeader>
            <CardTitle>Recent Import Jobs</CardTitle>
          </CardHeader>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="bg-slate-100 dark:bg-slate-900 text-slate-500 uppercase text-[10px]">
                <tr>
                  <th className="px-4 py-2 text-left">Job ID</th>
                  <th className="px-4 py-2 text-left">File</th>
                  <th className="px-4 py-2 text-left">CRS</th>
                  <th className="px-4 py-2 text-right">Imported</th>
                  <th className="px-4 py-2 text-right">Rejected</th>
                  <th className="px-4 py-2 text-left">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {history.map((h) => (
                  <tr key={h.id}>
                    <td className="px-4 py-2 font-mono text-cyan-500">{h.job_uid}</td>
                    <td className="px-4 py-2">{h.filename}</td>
                    <td className="px-4 py-2 font-mono">{h.declared_crs}</td>
                    <td className="px-4 py-2 text-right font-mono text-emerald-500">{h.imported_rows}</td>
                    <td className="px-4 py-2 text-right font-mono text-red-500">{h.rejected_rows}</td>
                    <td className="px-4 py-2 text-slate-400">{formatDate(h.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  )
}
