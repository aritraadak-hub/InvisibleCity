import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Layers, Search, X } from 'lucide-react'
import { api } from '@/services/api'
import { InfrastructureMapView, type MapFeatureProps } from '@/maps/InfrastructureMapView'
import { Card, CardContent, Input, Select } from '@/components/ui'
import { UtilityBadge, VerificationBadge } from '@/components/StatusBadges'
import { UNCERTAINTY_COLORS, UTILITY_COLORS, UTILITY_LABELS } from '@/lib/utils'

const ALL_UTILITIES = ['water', 'sewer', 'stormwater', 'electricity', 'telecom', 'other']

export function MapPage() {
  const [visibleTypes, setVisibleTypes] = useState<string[]>(ALL_UTILITIES)
  const [statusFilter, setStatusFilter] = useState('all')
  const [search, setSearch] = useState('')
  const [styleBy, setStyleBy] = useState<'utility' | 'uncertainty'>('utility')
  const [showExcavations, setShowExcavations] = useState(true)
  const [selected, setSelected] = useState<MapFeatureProps | null>(null)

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

  const toggleType = (code: string) => {
    setVisibleTypes((prev) =>
      prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code]
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight">Interactive Infrastructure Map</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            PostGIS vector layers rendered via MapLibre GL JS · Public basemap (no paid API keys)
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs font-mono text-slate-500 dark:text-slate-400">
          <Layers className="h-4 w-4 text-cyan-500" />
          {isFetching ? 'Loading...' : `${features?.count ?? 0} utility feature(s) visible`}
        </div>
      </div>

      {/* Controls bar */}
      <Card>
        <CardContent className="p-3 flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px] max-w-xs">
            <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search UID, corridor, ward..."
              className="pl-8 h-8 text-xs"
            />
          </div>

          <Select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="h-8 text-xs"
          >
            <option value="all">All Verification Statuses</option>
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
            <option value="utility">Color by Utility Type</option>
            <option value="uncertainty">Color by Uncertainty Status</option>
          </Select>

          <label className="flex items-center gap-1.5 text-xs cursor-pointer select-none">
            <input
              type="checkbox"
              checked={showExcavations}
              onChange={(e) => setShowExcavations(e.target.checked)}
              className="accent-cyan-600"
            />
            Excavation Zones
          </label>
        </CardContent>
      </Card>

      {/* Layer toggle chips */}
      <div className="flex flex-wrap gap-2">
        {ALL_UTILITIES.map((code) => {
          const active = visibleTypes.includes(code)
          return (
            <button
              key={code}
              onClick={() => toggleType(code)}
              className={`flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium transition-all cursor-pointer ${
                active
                  ? 'border-cyan-500/40 bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 shadow-xs'
                  : 'border-slate-200 dark:border-slate-800 bg-transparent text-slate-400 opacity-60'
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
      </div>

      {/* Map + Details panel */}
      <div className="grid grid-cols-1 xl:grid-cols-4 gap-4">
        <div className={selected ? 'xl:col-span-3' : 'xl:col-span-4'}>
          <InfrastructureMapView
            features={features}
            excavations={showExcavations ? excavations : undefined}
            styleBy={styleBy}
            onSelectFeature={setSelected}
            heightClass="h-[600px]"
          />
        </div>

        {selected && (
          <Card className="h-[600px] overflow-y-auto">
            <CardContent className="p-4 space-y-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-[11px] font-mono text-cyan-600 dark:text-cyan-400">
                    {selected.asset_uid}
                  </div>
                  <h3 className="text-sm font-semibold leading-snug">{selected.name}</h3>
                </div>
                <button
                  onClick={() => setSelected(null)}
                  className="text-slate-400 hover:text-slate-200 cursor-pointer"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="flex flex-wrap gap-1.5">
                <UtilityBadge code={selected.utility_type} name={selected.utility_name} />
                <VerificationBadge status={selected.verification_status} />
              </div>

              <div className="space-y-2 text-xs border-t border-slate-100 dark:border-slate-800 pt-3">
                <InfoRow
                  label="Recorded Depth"
                  value={
                    selected.recorded_depth_m !== null && selected.recorded_depth_m !== undefined
                      ? `${Number(selected.recorded_depth_m).toFixed(2)} m`
                      : 'Missing'
                  }
                />
                <InfoRow
                  label="Diameter"
                  value={selected.diameter_mm ? `${selected.diameter_mm} mm` : '—'}
                />
                <InfoRow label="Material" value={selected.material || 'Missing'} />
                <InfoRow label="Condition" value={selected.condition || 'Unknown'} />
                <InfoRow
                  label="Install Year"
                  value={selected.installation_year ? String(selected.installation_year) : '—'}
                />
                <InfoRow
                  label="Confidence"
                  value={
                    selected.confidence_score !== null && selected.confidence_score !== undefined
                      ? `${Number(selected.confidence_score).toFixed(0)}%`
                      : '—'
                  }
                />
                <InfoRow label="Ward / Sector" value={selected.ward_zone || '—'} />
                <InfoRow label="Source" value={selected.source_name || 'Unlinked'} />
                <InfoRow label="Reference" value={selected.source_reference || '—'} />
                <InfoRow
                  label="Open Quality Issues"
                  value={String(selected.open_issue_count ?? 0)}
                />
              </div>

              {selected.is_synthetic && (
                <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-2.5 text-[11px] text-amber-800 dark:text-amber-300">
                  Synthetic demonstration record. Locations are fictional and require field locating
                  in real operations.
                </div>
              )}
            </CardContent>
          </Card>
        )}
      </div>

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
          <span className="flex items-center gap-1.5 ml-auto">
            <span className="h-3 w-5 rounded border-2 border-dashed border-orange-500 bg-orange-500/25" />
            Excavation Footprint
          </span>
        </CardContent>
      </Card>
    </div>
  )
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-3">
      <span className="text-slate-500 dark:text-slate-400">{label}</span>
      <span className="font-mono text-right text-slate-900 dark:text-slate-100">{value}</span>
    </div>
  )
}
