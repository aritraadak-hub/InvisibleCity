import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  Box,
  Layers,
  MapPin,
  Ruler,
  Scissors,
  Search,
  Trash2,
} from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/services/api'
import {
  InfrastructureMapView,
  type MapBasemapMode,
  type MapFeatureProps,
} from '@/maps/InfrastructureMapView'
import { AssetDetailDrawer, type DrawerAssetData } from '@/components/AssetDetailDrawer'
import { CrossSectionPanel } from '@/components/CrossSectionPanel'
import { Button, Card, CardContent, Input, Select } from '@/components/ui'
import { UNCERTAINTY_COLORS, UTILITY_COLORS, UTILITY_LABELS } from '@/lib/utils'
import type { CrossSectionResponse } from '@/types'

const ALL_UTILITIES = ['water', 'sewer', 'stormwater', 'electricity', 'telecom', 'other']

function haversineMeters(a: [number, number], b: [number, number]): number {
  const R = 6371000
  const toRad = (deg: number) => (deg * Math.PI) / 180
  const dLat = toRad(b[1] - a[1])
  const dLon = toRad(b[0] - a[0])
  const s =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(a[1])) * Math.cos(toRad(b[1])) * Math.sin(dLon / 2) ** 2
  return 2 * R * Math.atan2(Math.sqrt(s), Math.sqrt(1 - s))
}

export function MapPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()

  const [mapMode, setMapMode] = useState<MapBasemapMode>('street')
  const [visibleTypes, setVisibleTypes] = useState<string[]>(ALL_UTILITIES)
  const [statusFilter, setStatusFilter] = useState('all')
  const [search, setSearch] = useState('')
  const [locationQuery, setLocationQuery] = useState('')
  const [placeResults, setPlaceResults] = useState<
    { display_name: string; lat: string; lon: string }[]
  >([])
  const [flyToCoord, setFlyToCoord] = useState<{ lon: number; lat: number; zoom?: number } | null>(
    null
  )
  const [styleBy, setStyleBy] = useState<'utility' | 'uncertainty'>('utility')
  const [showExcavations, setShowExcavations] = useState(true)
  const [selected, setSelected] = useState<DrawerAssetData | null>(null)

  // Interactive tools: none | measure | cross_section
  const [activeTool, setActiveTool] = useState<'none' | 'measure' | 'cross_section'>('none')
  const [measurePts, setMeasurePts] = useState<[number, number][]>([])
  const [transectPts, setTransectPts] = useState<[number, number][]>([])
  const [crossSection, setCrossSection] = useState<CrossSectionResponse | null>(null)
  const [sectionLoading, setSectionLoading] = useState(false)
  const [highlightedUid, setHighlightedUid] = useState<string | null>(null)

  const { data: features, isFetching } = useQuery({
    queryKey: ['map-features', visibleTypes.join(','), statusFilter, search],
    queryFn: () =>
      api.getMapFeatures({
        utilityTypes: visibleTypes,
        verificationStatus: statusFilter,
        search,
      }),
  })

  const { data: excavations } = useQuery({
    queryKey: ['map-excavations'],
    queryFn: api.getMapExcavations,
  })

  // Deep-link ?asset=UID
  useEffect(() => {
    const targetUid = searchParams.get('asset')
    if (!targetUid || !features?.features?.length) return
    const match = features.features.find(
      (f) => (f.properties as MapFeatureProps | null)?.asset_uid === targetUid
    )
    if (match && match.properties) {
      const p = match.properties as unknown as MapFeatureProps
      setSelected(p)
      setHighlightedUid(p.asset_uid)
      if (match.geometry.type === 'LineString' && match.geometry.coordinates.length > 0) {
        const mid = match.geometry.coordinates[Math.floor(match.geometry.coordinates.length / 2)]
        setFlyToCoord({ lon: mid[0], lat: mid[1], zoom: 16.5 })
      }
    }
  }, [searchParams, features])

  const measureDistanceM = useMemo(() => {
    let total = 0
    for (let i = 1; i < measurePts.length; i++) {
      total += haversineMeters(measurePts[i - 1], measurePts[i])
    }
    return total
  }, [measurePts])

  const handlePlaceSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!locationQuery.trim()) return
    try {
      const res = await api.searchPlace(locationQuery.trim())
      setPlaceResults(res)
      if (res.length === 0) toast.info('No geographic locations matched that query.')
    } catch {
      toast.error('Location search unavailable right now.')
    }
  }

  const handleMapClickCoord = (coord: [number, number]) => {
    if (activeTool === 'measure') {
      setMeasurePts((prev) => [...prev, coord])
    } else if (activeTool === 'cross_section') {
      setTransectPts((prev) => (prev.length >= 2 ? [coord] : [...prev, coord]))
      setCrossSection(null)
    }
  }

  const runCrossSection = async () => {
    if (transectPts.length < 2) {
      toast.error('Click 2 points across the map to draw a cross-section line.')
      return
    }
    setSectionLoading(true)
    try {
      const data = await api.computeCrossSection(
        { type: 'LineString', coordinates: transectPts },
        12.0
      )
      setCrossSection(data)
      if (data.count === 0) toast.info('No utility records intersected this transect corridor.')
      else toast.success(`Cross-section computed: ${data.count} utility record(s) found.`)
    } catch (err) {
      toast.error((err as Error).message)
    } finally {
      setSectionLoading(false)
    }
  }

  const toggleType = (code: string) => {
    setVisibleTypes((prev) =>
      prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code]
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight">Interactive Infrastructure Map</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Real-world streets, satellite &amp; underground modes · PostGIS vector layers · Measurement &amp; Cross-Section tools
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-lg border border-slate-200 dark:border-slate-700 overflow-hidden text-xs">
            {(
              [
                ['street', 'Street Map'],
                ['satellite', 'Satellite'],
                ['underground', 'Underground'],
              ] as [MapBasemapMode, string][]
            ).map(([mode, label]) => (
              <button
                key={mode}
                onClick={() => setMapMode(mode)}
                className={`px-3 py-1.5 font-medium transition-colors cursor-pointer ${
                  mapMode === mode
                    ? 'bg-cyan-600 text-white'
                    : 'bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <Button size="sm" variant="outline" onClick={() => navigate('/underground')}>
            <Box className="h-3.5 w-3.5" />
            3D Explorer
          </Button>
        </div>
      </div>

      {/* Search & Tools bar */}
      <Card>
        <CardContent className="p-3 flex flex-wrap items-center gap-2.5">
          {/* Asset search */}
          <div className="relative min-w-[180px] flex-1 max-w-[230px]">
            <Search className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter utility ID / name..."
              className="pl-8 h-8 text-xs"
            />
          </div>

          {/* Location geocoder */}
          <form onSubmit={handlePlaceSearch} className="relative flex items-center gap-1">
            <MapPin className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-cyan-500" />
            <Input
              value={locationQuery}
              onChange={(e) => setLocationQuery(e.target.value)}
              placeholder="Find address / landmark..."
              className="pl-8 h-8 text-xs w-48"
            />
            <Button size="sm" type="submit" variant="outline" className="h-8">
              Go
            </Button>
          </form>

          <Select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="h-8 text-xs"
          >
            <option value="all">All Statuses</option>
            <option value="Verified">Verified</option>
            <option value="Approximate">Approximate</option>
            <option value="Conflicting">Conflicting</option>
            <option value="Unverified">Unverified</option>
            <option value="Unknown">Unknown</option>
          </Select>

          <Select
            value={styleBy}
            onChange={(e) => setStyleBy(e.target.value as 'utility' | 'uncertainty')}
            className="h-8 text-xs"
          >
            <option value="utility">Style: Utility Type</option>
            <option value="uncertainty">Style: Uncertainty</option>
          </Select>

          <label className="flex items-center gap-1.5 text-xs cursor-pointer">
            <input
              type="checkbox"
              checked={showExcavations}
              onChange={(e) => setShowExcavations(e.target.checked)}
              className="accent-cyan-600"
            />
            Excavations
          </label>

          {/* Interactive Tool Buttons */}
          <div className="flex items-center gap-1.5 ml-auto">
            <Button
              size="sm"
              variant={activeTool === 'measure' ? 'secondary' : 'outline'}
              onClick={() => {
                setActiveTool((t) => (t === 'measure' ? 'none' : 'measure'))
                setCrossSection(null)
              }}
            >
              <Ruler className="h-3.5 w-3.5" />
              Measure
            </Button>
            <Button
              size="sm"
              variant={activeTool === 'cross_section' ? 'secondary' : 'outline'}
              onClick={() => {
                setActiveTool((t) => (t === 'cross_section' ? 'none' : 'cross_section'))
                setMeasurePts([])
              }}
            >
              <Scissors className="h-3.5 w-3.5" />
              Cross Section
            </Button>
            {(measurePts.length > 0 || transectPts.length > 0 || crossSection) && (
              <Button
                size="sm"
                variant="ghost"
                onClick={() => {
                  setMeasurePts([])
                  setTransectPts([])
                  setCrossSection(null)
                  setHighlightedUid(null)
                  setActiveTool('none')
                }}
              >
                <Trash2 className="h-3.5 w-3.5" />
              </Button>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Address Search results */}
      {placeResults.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {placeResults.map((p, idx) => (
            <button
              key={idx}
              onClick={() => {
                setFlyToCoord({ lon: Number(p.lon), lat: Number(p.lat), zoom: 16 })
                setPlaceResults([])
              }}
              className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 text-[11px] text-cyan-700 dark:text-cyan-300 hover:bg-cyan-500/20 cursor-pointer max-w-xs truncate"
            >
              📍 {p.display_name}
            </button>
          ))}
        </div>
      )}

      {/* Active tool status strip */}
      {activeTool === 'measure' && (
        <div className="flex items-center justify-between rounded-lg border border-yellow-500/35 bg-yellow-500/10 px-4 py-2 text-xs text-yellow-800 dark:text-yellow-300">
          <span>
            Measurement mode active — click points on the map ({measurePts.length} vertices).
          </span>
          <span className="font-mono font-bold">
            {measureDistanceM >= 1000
              ? `${(measureDistanceM / 1000).toFixed(3)} km`
              : `${measureDistanceM.toFixed(1)} m`}
          </span>
        </div>
      )}

      {activeTool === 'cross_section' && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-pink-500/35 bg-pink-500/10 px-4 py-2 text-xs text-pink-800 dark:text-pink-300">
          <span>
            Cross-section mode — click 2 points across the street to slice underground utilities ({transectPts.length}/2 placed).
          </span>
          <Button
            size="sm"
            disabled={transectPts.length < 2 || sectionLoading}
            onClick={runCrossSection}
          >
            {sectionLoading ? 'Analyzing...' : 'Generate Cross Section'}
          </Button>
        </div>
      )}

      {/* Utility Layer Toggle Pills */}
      <div className="flex flex-wrap items-center gap-2">
        {ALL_UTILITIES.map((code) => {
          const active = visibleTypes.includes(code)
          return (
            <button
              key={code}
              onClick={() => toggleType(code)}
              className={`flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium transition-all cursor-pointer ${
                active
                  ? 'border-cyan-500/40 bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 shadow-xs'
                  : 'border-slate-200 dark:border-slate-800 bg-transparent text-slate-400 opacity-55'
              }`}
            >
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: UTILITY_COLORS[code] }}
              />
              {UTILITY_LABELS[code]}
            </button>
          )
        })}
        <span className="ml-auto text-[11px] font-mono text-slate-400 flex items-center gap-1.5">
          <Layers className="h-3.5 w-3.5 text-cyan-500" />
          {isFetching ? 'Loading...' : `${features?.count ?? 0} features`}
        </span>
      </div>

      {/* Main MapLibre Viewport */}
      <InfrastructureMapView
        features={features}
        excavations={showExcavations ? excavations : undefined}
        mapMode={mapMode}
        styleBy={styleBy}
        drawingMode={activeTool !== 'none'}
        measurePoints={measurePts}
        transectPoints={transectPts}
        highlightAssetUids={highlightedUid ? [highlightedUid] : []}
        flyToCoord={flyToCoord}
        onMapClickCoord={handleMapClickCoord}
        onSelectFeature={(props) => {
          setSelected(props)
          setHighlightedUid(props.asset_uid)
        }}
        heightClass="h-[580px]"
      />

      {/* Cross Section SVG Profile */}
      {crossSection && (
        <CrossSectionPanel
          data={crossSection}
          selectedUid={highlightedUid}
          onSelectUtility={(u) => {
            setHighlightedUid(u.asset_uid)
            setSelected({
              id: u.asset_id,
              asset_uid: u.asset_uid,
              name: u.name,
              utility_type: u.utility_type,
              utility_name: u.utility_name,
              verification_status: u.verification_status,
              recorded_depth_m: u.recorded_depth_m,
              diameter_mm: u.diameter_mm,
              material: u.material,
              condition: u.condition,
              source_name: u.source_name,
              is_synthetic: true,
            })
          }}
          onClose={() => setCrossSection(null)}
        />
      )}

      {/* Legend */}
      <Card>
        <CardContent className="p-3 flex flex-wrap items-center gap-x-5 gap-y-2 text-[11px]">
          <span className="font-semibold text-slate-600 dark:text-slate-300">
            {styleBy === 'utility' ? 'Utility Legend:' : 'Uncertainty Legend:'}
          </span>
          {styleBy === 'utility'
            ? ALL_UTILITIES.map((c) => (
                <span key={c} className="flex items-center gap-1.5">
                  <span
                    className="h-2.5 w-6 rounded-full"
                    style={{ backgroundColor: UTILITY_COLORS[c] }}
                  />
                  {UTILITY_LABELS[c]}
                </span>
              ))
            : Object.entries(UNCERTAINTY_COLORS).map(([k, v]) => (
                <span key={k} className="flex items-center gap-1.5">
                  <span
                    className="h-2.5 w-6 rounded-full border border-dashed border-white/50"
                    style={{ backgroundColor: v }}
                  />
                  {k}
                </span>
              ))}
          <span className="flex items-center gap-1.5 ml-auto text-slate-400">
            <span className="h-3 w-5 rounded border-2 border-dashed border-orange-500 bg-orange-500/25" />
            Excavation Zone
          </span>
        </CardContent>
      </Card>

      <AssetDetailDrawer asset={selected} onClose={() => setSelected(null)} />
    </div>
  )
}
