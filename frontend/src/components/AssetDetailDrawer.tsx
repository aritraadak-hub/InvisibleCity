import { useNavigate } from 'react-router-dom'
import { Box, MapPin, ShieldAlert, X } from 'lucide-react'
import { Button } from '@/components/ui'
import { UtilityBadge, VerificationBadge } from '@/components/StatusBadges'
import { formatDateTime } from '@/lib/utils'

export interface DrawerAssetData {
  id?: number
  asset_uid: string
  name: string
  utility_type: string
  utility_name?: string
  verification_status: string
  confidence_score?: number | null
  recorded_depth_m?: number | null
  diameter_mm?: number | null
  material?: string | null
  condition?: string | null
  installation_year?: number | null
  ward_zone?: string | null
  source_name?: string | null
  source_reference?: string | null
  geometry_type?: string | null
  open_issue_count?: number
  updated_at?: string | null
  is_synthetic?: boolean
}

export function AssetDetailDrawer({
  asset,
  onClose,
}: {
  asset: DrawerAssetData | null
  onClose: () => void
}) {
  const navigate = useNavigate()
  if (!asset) return null

  return (
    <div className="fixed inset-y-0 right-0 z-50 w-full max-w-sm border-l border-slate-200 bg-white/98 shadow-2xl backdrop-blur-md dark:border-cyan-500/25 dark:bg-[#0a1222]/98 flex flex-col">
      <div className="flex items-start justify-between gap-3 border-b border-slate-200 dark:border-slate-800 px-5 py-4">
        <div>
          <div className="text-[11px] font-mono font-semibold text-cyan-600 dark:text-cyan-400">
            {asset.asset_uid}
          </div>
          <h3 className="text-sm font-semibold leading-snug text-slate-900 dark:text-white">
            {asset.name}
          </h3>
        </div>
        <button
          onClick={onClose}
          className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-white cursor-pointer"
          aria-label="Close detail drawer"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-5 space-y-4 text-xs">
        <div className="flex flex-wrap gap-1.5">
          <UtilityBadge code={asset.utility_type} name={asset.utility_name || asset.utility_type} />
          <VerificationBadge status={asset.verification_status} />
        </div>

        <div className="grid grid-cols-2 gap-2.5">
          <MetricBox
            label="Recorded Depth"
            value={
              asset.recorded_depth_m !== null && asset.recorded_depth_m !== undefined
                ? `${Number(asset.recorded_depth_m).toFixed(2)} m`
                : 'Unknown'
            }
            warn={asset.recorded_depth_m === null || asset.recorded_depth_m === undefined}
          />
          <MetricBox
            label="Diameter"
            value={asset.diameter_mm ? `${asset.diameter_mm} mm` : '—'}
          />
          <MetricBox
            label="Confidence"
            value={
              asset.confidence_score !== null && asset.confidence_score !== undefined
                ? `${Number(asset.confidence_score).toFixed(0)}%`
                : '—'
            }
          />
          <MetricBox
            label="Open Issues"
            value={String(asset.open_issue_count ?? 0)}
            warn={(asset.open_issue_count ?? 0) > 0}
          />
        </div>

        <div className="space-y-2 border-t border-slate-100 dark:border-slate-800 pt-3">
          <DetailRow label="Geometry Type" value={asset.geometry_type || 'LineString'} />
          <DetailRow label="Material" value={asset.material || 'Missing'} />
          <DetailRow label="Condition" value={asset.condition || 'Unknown'} />
          <DetailRow
            label="Installation Year"
            value={asset.installation_year ? String(asset.installation_year) : '—'}
          />
          <DetailRow label="Ward / Sector" value={asset.ward_zone || '—'} />
          <DetailRow label="Source" value={asset.source_name || 'Unlinked'} />
          <DetailRow label="Source Ref" value={asset.source_reference || '—'} />
          <DetailRow label="Last Updated" value={formatDateTime(asset.updated_at)} />
        </div>

        {asset.is_synthetic && (
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-[11px] text-amber-800 dark:text-amber-300 flex gap-2">
            <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5 text-amber-500" />
            <span>
              Synthetic demonstration record. Real-world basemap geography does not imply actual
              buried infrastructure at this location.
            </span>
          </div>
        )}
      </div>

      <div className="border-t border-slate-200 dark:border-slate-800 p-4 grid grid-cols-2 gap-2">
        <Button
          size="sm"
          variant="outline"
          onClick={() => {
            navigate(`/map?asset=${encodeURIComponent(asset.asset_uid)}`)
            onClose()
          }}
        >
          <MapPin className="h-3.5 w-3.5" />
          Locate on Map
        </Button>
        <Button
          size="sm"
          onClick={() => {
            navigate(`/underground?asset=${encodeURIComponent(asset.asset_uid)}`)
            onClose()
          }}
        >
          <Box className="h-3.5 w-3.5" />
          Explore 3D
        </Button>
      </div>
    </div>
  )
}

function MetricBox({
  label,
  value,
  warn = false,
}: {
  label: string
  value: string
  warn?: boolean
}) {
  return (
    <div className="rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/70 p-2.5">
      <div className="text-[10px] text-slate-500">{label}</div>
      <div
        className={`font-mono text-sm font-semibold mt-0.5 ${
          warn ? 'text-amber-500' : 'text-slate-900 dark:text-white'
        }`}
      >
        {value}
      </div>
    </div>
  )
}

function DetailRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-3">
      <span className="text-slate-500 dark:text-slate-400">{label}</span>
      <span className="font-mono text-right text-slate-900 dark:text-slate-100">{value}</span>
    </div>
  )
}
