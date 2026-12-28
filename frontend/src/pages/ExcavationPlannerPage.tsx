import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Download, PenTool, RotateCcw, ShieldAlert, Undo2 } from 'lucide-react'
import { api, triggerBrowserDownload } from '@/services/api'
import { useAuth } from '@/hooks/useAuth'
import { InfrastructureMapView } from '@/maps/InfrastructureMapView'
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from '@/components/ui'
import { PriorityBadge, UtilityBadge, VerificationBadge } from '@/components/StatusBadges'
import { SAFETY_WARNING, formatDateTime } from '@/lib/utils'
import type { ExcavationAssessment } from '@/types'

export function ExcavationPlannerPage() {
  const [drawingMode, setDrawingMode] = useState(false)
  const [drawnPoints, setDrawnPoints] = useState<[number, number][]>([])
  const [siteName, setSiteName] = useState('')
  const [description, setDescription] = useState('')
  const [bufferM, setBufferM] = useState('15')
  const [selectedAssessment, setSelectedAssessment] = useState<ExcavationAssessment | null>(null)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  const { hasPermission } = useAuth()
  const qc = useQueryClient()

  const { data: mapFeatures } = useQuery({
    queryKey: ['map-features-excavation'],
    queryFn: () => api.getMapFeatures({}),
  })
  const { data: assessments } = useQuery({
    queryKey: ['excavation-assessments'],
    queryFn: api.getAssessments,
  })
  const { data: mapExcavations } = useQuery({
    queryKey: ['map-excavations'],
    queryFn: api.getMapExcavations,
  })

  const activeAssessment = selectedAssessment || assessments?.[0] || null
  const highlightUids = activeAssessment?.conflicts.map((c) => c.asset_uid_ref) || []

  const assessMutation = useMutation({
    mutationFn: () => {
      if (drawnPoints.length < 3) {
        throw new Error('Click at least 3 points on the map to define an excavation polygon.')
      }
      const ring = [...drawnPoints, drawnPoints[0]]
      return api.createAssessment({
        name: siteName.trim() || 'Proposed Excavation Footprint',
        description: description.trim() || undefined,
        buffer_distance_m: Number(bufferM) || 15,
        polygon_geojson: { type: 'Polygon', coordinates: [ring] },
      })
    },
    onSuccess: (created) => {
      setErrorMsg(null)
      setSelectedAssessment(created)
      setDrawingMode(false)
      setDrawnPoints([])
      setSiteName('')
      setDescription('')
      qc.invalidateQueries({ queryKey: ['excavation-assessments'] })
      qc.invalidateQueries({ queryKey: ['map-excavations'] })
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] })
    },
    onError: (err) => setErrorMsg((err as Error).message),
  })

  const downloadScreeningReport = async (fmt: 'pdf' | 'csv') => {
    if (!activeAssessment) return
    const { blob, filename } = await api.generateReport({
      report_type: 'excavation_screening',
      format: fmt,
      assessment_id: activeAssessment.id,
      title: `Excavation Screening — ${activeAssessment.name}`,
    })
    triggerBrowserDownload(blob, filename)
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight">Excavation Planner &amp; Conflict Screening</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Draw a proposed dig boundary to run PostGIS <code className="font-mono">ST_Intersects</code> &amp; <code className="font-mono">ST_DWithin</code> screening
          </p>
        </div>
        {hasPermission('excavation:create') && (
          <div className="flex flex-wrap gap-2">
            <Button
              variant={drawingMode ? 'secondary' : 'primary'}
              size="sm"
              onClick={() => setDrawingMode((d) => !d)}
            >
              <PenTool className="h-3.5 w-3.5" />
              {drawingMode ? 'Drawing Active (Click Map)' : 'Draw Excavation Polygon'}
            </Button>
            {drawnPoints.length > 0 && (
              <>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setDrawnPoints((p) => p.slice(0, -1))}
                >
                  <Undo2 className="h-3.5 w-3.5" />
                  Undo Vertex
                </Button>
                <Button variant="outline" size="sm" onClick={() => setDrawnPoints([])}>
                  <RotateCcw className="h-3.5 w-3.5" />
                  Clear
                </Button>
              </>
            )}
          </div>
        )}
      </div>

      {/* Mandatory safety warning banner */}
      <div className="rounded-xl border border-orange-500/40 bg-orange-500/10 p-3.5 flex items-start gap-3 text-xs text-orange-900 dark:text-orange-200">
        <ShieldAlert className="h-5 w-5 shrink-0 text-orange-500 mt-0.5" />
        <div>
          <div className="font-semibold mb-0.5">Record-Based Screening Notice — Not Excavation Clearance</div>
          <p>{SAFETY_WARNING}</p>
        </div>
      </div>

      {/* Map + Assessment Form */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="xl:col-span-2">
          <InfrastructureMapView
            features={mapFeatures}
            excavations={mapExcavations}
            mapMode="street"
            drawingMode={drawingMode}
            drawnPoints={drawnPoints}
            highlightAssetUids={highlightUids}
            onMapClickCoord={(pt) => setDrawnPoints((prev) => [...prev, pt])}
            heightClass="h-[460px]"
          />
          {drawingMode && (
            <p className="mt-2 text-xs text-cyan-600 dark:text-cyan-400 font-mono">
              Click on the map to add polygon vertices ({drawnPoints.length} placed; minimum 3 required).
            </p>
          )}
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Run Screening Assessment</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            {errorMsg && (
              <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-2.5 text-red-400">
                {errorMsg}
              </div>
            )}
            <div>
              <label className="block font-medium mb-1">Proposed Excavation Site Name</label>
              <Input
                value={siteName}
                onChange={(e) => setSiteName(e.target.value)}
                placeholder="e.g. Residency Rd Valve Replacement Pit"
              />
            </div>
            <div>
              <label className="block font-medium mb-1">Description (optional)</label>
              <Input
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Depth/purpose note"
              />
            </div>
            <div>
              <label className="block font-medium mb-1">Review Buffer Distance (meters)</label>
              <Input
                type="number"
                min={1}
                max={500}
                value={bufferM}
                onChange={(e) => setBufferM(e.target.value)}
              />
            </div>
            <div className="rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/60 p-2.5 font-mono text-[11px]">
              Vertices placed: <strong>{drawnPoints.length}</strong>{' '}
              {drawnPoints.length >= 3 ? '✓ ready to assess' : '(draw polygon on map)'}
            </div>
            {hasPermission('excavation:create') && (
              <Button
                className="w-full"
                disabled={drawnPoints.length < 3 || assessMutation.isPending}
                onClick={() => assessMutation.mutate()}
              >
                {assessMutation.isPending ? 'Running PostGIS Analysis...' : 'Run PostGIS Screening'}
              </Button>
            )}

            <div className="pt-3 border-t border-slate-100 dark:border-slate-800">
              <div className="font-semibold mb-2 text-[11px] uppercase tracking-wider text-slate-400">
                Saved Assessment History
              </div>
              <div className="space-y-1.5 max-h-48 overflow-y-auto">
                {assessments?.map((a) => (
                  <button
                    key={a.id}
                    onClick={() => setSelectedAssessment(a)}
                    className={`w-full text-left rounded-lg border p-2 transition-colors cursor-pointer ${
                      activeAssessment?.id === a.id
                        ? 'border-cyan-500/50 bg-cyan-500/10'
                        : 'border-slate-200 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-900/50'
                    }`}
                  >
                    <div className="flex justify-between font-medium">
                      <span className="truncate">{a.name}</span>
                      <span className="font-mono text-[10px] text-cyan-500">{a.assessment_uid}</span>
                    </div>
                    <div className="text-[10px] text-slate-400 mt-0.5 font-mono">
                      {a.intersecting_count} intersect · {a.nearby_count} nearby · {a.conflicting_count} conflict
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Selected assessment results */}
      {activeAssessment && (
        <Card>
          <CardHeader className="flex-wrap gap-3">
            <div>
              <CardTitle>
                {activeAssessment.name}{' '}
                <span className="font-mono text-xs text-cyan-500 ml-2">
                  {activeAssessment.assessment_uid}
                </span>
              </CardTitle>
              <p className="text-[11px] text-slate-400 mt-0.5">
                {formatDateTime(activeAssessment.created_at)} · Area{' '}
                {activeAssessment.area_sqm.toFixed(1)} m² · Buffer{' '}
                {activeAssessment.buffer_distance_m.toFixed(0)} m
              </p>
            </div>
            <div className="flex gap-2">
              <Button size="sm" variant="outline" onClick={() => downloadScreeningReport('csv')}>
                <Download className="h-3.5 w-3.5" />
                CSV
              </Button>
              <Button size="sm" onClick={() => downloadScreeningReport('pdf')}>
                <Download className="h-3.5 w-3.5" />
                PDF Report
              </Button>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-xs text-slate-700 dark:text-slate-300">{activeAssessment.summary}</p>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead className="bg-slate-100 dark:bg-slate-900 text-slate-500 uppercase text-[10px]">
                  <tr>
                    <th className="px-3 py-2 text-left">Asset UID</th>
                    <th className="px-3 py-2 text-left">Name</th>
                    <th className="px-3 py-2 text-left">Utility</th>
                    <th className="px-3 py-2 text-left">Relationship</th>
                    <th className="px-3 py-2 text-right">Distance (m)</th>
                    <th className="px-3 py-2 text-left">Evidence</th>
                    <th className="px-3 py-2 text-left">Priority</th>
                    <th className="px-3 py-2 text-left">Explanation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {activeAssessment.conflicts.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="px-3 py-6 text-center text-slate-400">
                        No intersecting or nearby records found in currently loaded data. Verify physically before excavation.
                      </td>
                    </tr>
                  ) : (
                    activeAssessment.conflicts.map((c) => (
                      <tr key={c.id}>
                        <td className="px-3 py-2 font-mono text-cyan-500">{c.asset_uid_ref}</td>
                        <td className="px-3 py-2">{c.asset_name}</td>
                        <td className="px-3 py-2">
                          <UtilityBadge code={c.utility_type} />
                        </td>
                        <td className="px-3 py-2 font-medium">{c.relationship_type}</td>
                        <td className="px-3 py-2 text-right font-mono">{c.distance_m.toFixed(2)}</td>
                        <td className="px-3 py-2">
                          <VerificationBadge status={c.verification_status} />
                        </td>
                        <td className="px-3 py-2">
                          <PriorityBadge category={c.priority_category} score={c.priority_score} />
                        </td>
                        <td className="px-3 py-2 text-slate-500 max-w-xs">{c.explanation}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
