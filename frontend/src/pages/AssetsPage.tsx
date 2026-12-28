import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ChevronLeft, ChevronRight, Pencil, Plus, Search, Trash2 } from 'lucide-react'
import { api } from '@/services/api'
import { useAuth } from '@/hooks/useAuth'
import type { UtilityAsset } from '@/types'
import {
  Button,
  Card,
  CardContent,
  Input,
  Modal,
  Select,
  Textarea,
} from '@/components/ui'
import { UtilityBadge, VerificationBadge } from '@/components/StatusBadges'
import { AssetDetailDrawer, type DrawerAssetData } from '@/components/AssetDetailDrawer'

export function AssetsPage() {
  const [searchParams] = useSearchParams()
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState(searchParams.get('search') || '')
  const [utilityType, setUtilityType] = useState(searchParams.get('utility_type') || 'all')
  const [statusFilter, setStatusFilter] = useState(searchParams.get('verification_status') || 'all')
  const [missingDepth, setMissingDepth] = useState(false)
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<UtilityAsset | null>(null)
  const [drawerAsset, setDrawerAsset] = useState<DrawerAssetData | null>(null)
  const [formError, setFormError] = useState<string | null>(null)

  const { hasPermission } = useAuth()
  const queryClient = useQueryClient()

  useEffect(() => {
    const q = searchParams.get('search')
    const ut = searchParams.get('utility_type')
    const vs = searchParams.get('verification_status')
    if (q !== null) setSearch(q)
    if (ut !== null) setUtilityType(ut)
    if (vs !== null) setStatusFilter(vs)
  }, [searchParams])

  const { data, isLoading } = useQuery({
    queryKey: ['assets', page, search, utilityType, statusFilter, missingDepth],
    queryFn: () =>
      api.getAssets({
        page,
        page_size: 15,
        search,
        utility_type: utilityType,
        verification_status: statusFilter,
        missing_depth: missingDepth,
      }),
  })

  const { data: sources } = useQuery({
    queryKey: ['sources'],
    queryFn: api.getDataSources,
  })

  const saveMutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      editing ? api.updateAsset(editing.id, payload) : api.createAsset(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['assets'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard-summary'] })
      queryClient.invalidateQueries({ queryKey: ['map-features'] })
      setModalOpen(false)
      setEditing(null)
    },
    onError: (err) => setFormError((err as Error).message),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.deleteAsset(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['assets'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard-summary'] })
    },
  })

  const [form, setForm] = useState({
    asset_uid: '',
    name: '',
    utility_type_code: 'water',
    material: '',
    diameter_mm: '',
    recorded_depth_m: '',
    installation_year: '',
    condition: 'Fair',
    verification_status: 'Unverified',
    confidence_score: '',
    ward_zone: '',
    source_id: '',
    source_reference: '',
    notes: '',
    wkt_lon_lat: '77.5940,12.9715;77.5960,12.9718',
  })

  const openCreate = () => {
    setEditing(null)
    setFormError(null)
    setForm({
      asset_uid: `NEW-WTR-${Math.floor(1000 + Math.random() * 9000)}`,
      name: '',
      utility_type_code: 'water',
      material: 'Ductile Iron',
      diameter_mm: '200',
      recorded_depth_m: '1.5',
      installation_year: '2025',
      condition: 'Good',
      verification_status: 'Unverified',
      confidence_score: '50',
      ward_zone: 'Ward 14 — Central Avenue',
      source_id: '',
      source_reference: '',
      notes: '',
      wkt_lon_lat: '77.5940,12.9715;77.5960,12.9718',
    })
    setModalOpen(true)
  }

  const openEdit = (a: UtilityAsset) => {
    setEditing(a)
    setFormError(null)
    setForm({
      asset_uid: a.asset_uid,
      name: a.name,
      utility_type_code: a.utility_type_code,
      material: a.material || '',
      diameter_mm: a.diameter_mm !== null && a.diameter_mm !== undefined ? String(a.diameter_mm) : '',
      recorded_depth_m:
        a.recorded_depth_m !== null && a.recorded_depth_m !== undefined
          ? String(a.recorded_depth_m)
          : '',
      installation_year: a.installation_year ? String(a.installation_year) : '',
      condition: a.condition,
      verification_status: a.verification_status,
      confidence_score:
        a.confidence_score !== null && a.confidence_score !== undefined
          ? String(a.confidence_score)
          : '',
      ward_zone: a.ward_zone || '',
      source_id: a.source_id ? String(a.source_id) : '',
      source_reference: a.source_reference || '',
      notes: a.notes || '',
      wkt_lon_lat: '',
    })
    setModalOpen(true)
  }

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault()
    setFormError(null)
    const payload: Record<string, unknown> = {
      name: form.name,
      utility_type_code: form.utility_type_code,
      material: form.material || null,
      diameter_mm: form.diameter_mm ? Number(form.diameter_mm) : null,
      recorded_depth_m: form.recorded_depth_m ? Number(form.recorded_depth_m) : null,
      installation_year: form.installation_year ? Number(form.installation_year) : null,
      condition: form.condition,
      verification_status: form.verification_status,
      confidence_score: form.confidence_score ? Number(form.confidence_score) : null,
      ward_zone: form.ward_zone || null,
      source_id: form.source_id ? Number(form.source_id) : null,
      source_reference: form.source_reference || null,
      notes: form.notes || null,
    }
    if (!editing) {
      payload.asset_uid = form.asset_uid
      const coords = form.wkt_lon_lat
        .split(';')
        .map((pair) => pair.split(',').map((n) => Number(n.trim())))
        .filter((p) => p.length === 2 && !Number.isNaN(p[0]) && !Number.isNaN(p[1]))
      if (coords.length >= 2) {
        payload.geometry_geojson = { type: 'LineString', coordinates: coords }
        payload.source_srid = 4326
      } else if (coords.length === 1) {
        payload.geometry_geojson = { type: 'Point', coordinates: coords[0] }
        payload.source_srid = 4326
      }
    }
    saveMutation.mutate(payload)
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight">Utility Assets Registry</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Searchable, filterable PostGIS inventory with full CRUD management
          </p>
        </div>
        {hasPermission('assets:write') && (
          <Button onClick={openCreate}>
            <Plus className="h-4 w-4" />
            Add Utility Asset
          </Button>
        )}
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-3 flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px] max-w-sm">
            <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400" />
            <Input
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setPage(1)
              }}
              placeholder="Search ID, name, material, ward..."
              className="pl-8 h-8 text-xs"
            />
          </div>
          <Select
            value={utilityType}
            onChange={(e) => {
              setUtilityType(e.target.value)
              setPage(1)
            }}
            className="h-8 text-xs"
          >
            <option value="all">All Utilities</option>
            <option value="water">Water</option>
            <option value="sewer">Sewer</option>
            <option value="stormwater">Stormwater</option>
            <option value="electricity">Electricity</option>
            <option value="telecom">Telecommunications</option>
            <option value="other">Other</option>
          </Select>
          <Select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value)
              setPage(1)
            }}
            className="h-8 text-xs"
          >
            <option value="all">All Statuses</option>
            <option value="Verified">Verified</option>
            <option value="Approximate">Approximate</option>
            <option value="Conflicting">Conflicting</option>
            <option value="Unverified">Unverified</option>
            <option value="Unknown">Unknown</option>
          </Select>
          <label className="flex items-center gap-1.5 text-xs cursor-pointer">
            <input
              type="checkbox"
              checked={missingDepth}
              onChange={(e) => {
                setMissingDepth(e.target.checked)
                setPage(1)
              }}
              className="accent-cyan-600"
            />
            Missing depth only
          </label>
        </CardContent>
      </Card>

      {/* Table */}
      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="bg-slate-100 dark:bg-slate-900/90 text-slate-600 dark:text-slate-400 uppercase tracking-wider text-[10px]">
              <tr>
                <th className="px-4 py-3 text-left">Asset ID</th>
                <th className="px-4 py-3 text-left">Name</th>
                <th className="px-4 py-3 text-left">Utility</th>
                <th className="px-4 py-3 text-left">Status</th>
                <th className="px-4 py-3 text-right">Depth (m)</th>
                <th className="px-4 py-3 text-right">Dia (mm)</th>
                <th className="px-4 py-3 text-left">Material</th>
                <th className="px-4 py-3 text-left">Year</th>
                <th className="px-4 py-3 text-right">Issues</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
              {isLoading ? (
                <tr>
                  <td colSpan={10} className="px-4 py-8 text-center text-slate-400">
                    Loading utility assets from PostgreSQL...
                  </td>
                </tr>
              ) : data?.items.length === 0 ? (
                <tr>
                  <td colSpan={10} className="px-4 py-8 text-center text-slate-400">
                    No matching utility assets found.
                  </td>
                </tr>
              ) : (
                data?.items.map((a) => (
                  <tr
                    key={a.id}
                    onClick={() =>
                      setDrawerAsset({
                        id: a.id,
                        asset_uid: a.asset_uid,
                        name: a.name,
                        utility_type: a.utility_type_code,
                        utility_name: a.utility_type_name,
                        verification_status: a.verification_status,
                        confidence_score: a.confidence_score,
                        recorded_depth_m: a.recorded_depth_m,
                        diameter_mm: a.diameter_mm,
                        material: a.material,
                        condition: a.condition,
                        installation_year: a.installation_year,
                        ward_zone: a.ward_zone,
                        source_name: a.source_name,
                        source_reference: a.source_reference,
                        geometry_type: a.geometry_type,
                        open_issue_count: a.open_issue_count,
                        updated_at: a.updated_at,
                        is_synthetic: a.is_synthetic,
                      })
                    }
                    className="hover:bg-slate-50 dark:hover:bg-slate-900/40 transition-colors cursor-pointer"
                  >
                    <td className="px-4 py-3 font-mono font-medium text-cyan-600 dark:text-cyan-400 whitespace-nowrap">
                      {a.asset_uid}
                    </td>
                    <td className="px-4 py-3 max-w-[220px] truncate" title={a.name}>
                      {a.name}
                    </td>
                    <td className="px-4 py-3">
                      <UtilityBadge code={a.utility_type_code} name={a.utility_type_name} />
                    </td>
                    <td className="px-4 py-3">
                      <VerificationBadge status={a.verification_status} />
                    </td>
                    <td className="px-4 py-3 text-right font-mono">
                      {a.recorded_depth_m !== null && a.recorded_depth_m !== undefined ? (
                        a.recorded_depth_m.toFixed(2)
                      ) : (
                        <span className="text-red-500">Missing</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right font-mono">{a.diameter_mm ?? '—'}</td>
                    <td className="px-4 py-3">{a.material || <span className="text-amber-500">Missing</span>}</td>
                    <td className="px-4 py-3 font-mono">{a.installation_year ?? '—'}</td>
                    <td className="px-4 py-3 text-right font-mono">
                      {a.open_issue_count > 0 ? (
                        <span className="text-amber-500 font-semibold">{a.open_issue_count}</span>
                      ) : (
                        '0'
                      )}
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                      {hasPermission('assets:write') && (
                        <button
                          onClick={() => openEdit(a)}
                          className="p-1.5 text-slate-400 hover:text-cyan-500 cursor-pointer"
                          title="Edit"
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                      )}
                      {hasPermission('assets:delete') && (
                        <button
                          onClick={() => {
                            if (confirm(`Delete utility asset ${a.asset_uid}?`)) {
                              deleteMutation.mutate(a.id)
                            }
                          }}
                          className="p-1.5 text-slate-400 hover:text-red-500 cursor-pointer"
                          title="Delete"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {data && (
          <div className="flex items-center justify-between border-t border-slate-100 dark:border-slate-800 px-4 py-3 text-xs text-slate-500">
            <span>
              Page {data.page} of {data.total_pages} · {data.total} total asset(s)
            </span>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
              >
                <ChevronLeft className="h-3.5 w-3.5" />
                Prev
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={page >= data.total_pages}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
                <ChevronRight className="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>
        )}
      </Card>

      {/* Create / Edit Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? `Edit Utility Asset — ${editing.asset_uid}` : 'Register New Utility Asset'}
      >
        <form onSubmit={handleSave} className="space-y-4">
          {formError && (
            <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-400">
              {formError}
            </div>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium block mb-1">Asset Unique ID</label>
              <Input
                required
                disabled={Boolean(editing)}
                value={form.asset_uid}
                onChange={(e) => setForm({ ...form, asset_uid: e.target.value })}
              />
            </div>
            <div>
              <label className="text-xs font-medium block mb-1">Utility Category</label>
              <Select
                className="w-full"
                value={form.utility_type_code}
                onChange={(e) => setForm({ ...form, utility_type_code: e.target.value })}
              >
                <option value="water">Water</option>
                <option value="sewer">Sewer</option>
                <option value="stormwater">Stormwater</option>
                <option value="electricity">Electricity</option>
                <option value="telecom">Telecommunications</option>
                <option value="other">Other Utilities</option>
              </Select>
            </div>
            <div className="sm:col-span-2">
              <label className="text-xs font-medium block mb-1">Asset Name</label>
              <Input
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
              />
            </div>
            <div>
              <label className="text-xs font-medium block mb-1">Material</label>
              <Input
                value={form.material}
                onChange={(e) => setForm({ ...form, material: e.target.value })}
              />
            </div>
            <div>
              <label className="text-xs font-medium block mb-1">Recorded Depth (m)</label>
              <Input
                type="number"
                step="0.01"
                value={form.recorded_depth_m}
                onChange={(e) => setForm({ ...form, recorded_depth_m: e.target.value })}
              />
            </div>
            <div>
              <label className="text-xs font-medium block mb-1">Diameter (mm)</label>
              <Input
                type="number"
                step="1"
                value={form.diameter_mm}
                onChange={(e) => setForm({ ...form, diameter_mm: e.target.value })}
              />
            </div>
            <div>
              <label className="text-xs font-medium block mb-1">Installation Year</label>
              <Input
                type="number"
                value={form.installation_year}
                onChange={(e) => setForm({ ...form, installation_year: e.target.value })}
              />
            </div>
            <div>
              <label className="text-xs font-medium block mb-1">Verification Status</label>
              <Select
                className="w-full"
                value={form.verification_status}
                onChange={(e) => setForm({ ...form, verification_status: e.target.value })}
              >
                <option value="Verified">Verified</option>
                <option value="Approximate">Approximate</option>
                <option value="Unverified">Unverified</option>
                <option value="Conflicting">Conflicting</option>
                <option value="Unknown">Unknown</option>
              </Select>
            </div>
            <div>
              <label className="text-xs font-medium block mb-1">Confidence Score (0-100)</label>
              <Input
                type="number"
                min={0}
                max={100}
                value={form.confidence_score}
                onChange={(e) => setForm({ ...form, confidence_score: e.target.value })}
              />
            </div>
            <div>
              <label className="text-xs font-medium block mb-1">Data Source</label>
              <Select
                className="w-full"
                value={form.source_id}
                onChange={(e) => setForm({ ...form, source_id: e.target.value })}
              >
                <option value="">None / Unlinked</option>
                {sources?.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <label className="text-xs font-medium block mb-1">Ward / Zone</label>
              <Input
                value={form.ward_zone}
                onChange={(e) => setForm({ ...form, ward_zone: e.target.value })}
              />
            </div>
            {!editing && (
              <div className="sm:col-span-2">
                <label className="text-xs font-medium block mb-1">
                  Coordinates (EPSG:4326 lon,lat pairs separated by ;)
                </label>
                <Input
                  value={form.wkt_lon_lat}
                  onChange={(e) => setForm({ ...form, wkt_lon_lat: e.target.value })}
                  className="font-mono text-xs"
                />
              </div>
            )}
            <div className="sm:col-span-2">
              <label className="text-xs font-medium block mb-1">Notes</label>
              <Textarea
                rows={2}
                value={form.notes}
                onChange={(e) => setForm({ ...form, notes: e.target.value })}
              />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={saveMutation.isPending}>
              {saveMutation.isPending ? 'Saving...' : editing ? 'Save Changes' : 'Create Asset'}
            </Button>
          </div>
        </form>
      </Modal>

      <AssetDetailDrawer asset={drawerAsset} onClose={() => setDrawerAsset(null)} />
    </div>
  )
}
