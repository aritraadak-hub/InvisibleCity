import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { Box, Eye, Map, RotateCcw, ShieldAlert } from 'lucide-react'
import { api } from '@/services/api'
import { Button, Card, CardContent } from '@/components/ui'
import { AssetDetailDrawer, type DrawerAssetData } from '@/components/AssetDetailDrawer'
import { UTILITY_COLORS, UTILITY_LABELS } from '@/lib/utils'
import type { UndergroundAsset3D } from '@/types'

const ALL_UTILITIES = ['water', 'sewer', 'stormwater', 'electricity', 'telecom', 'other']

export function UndergroundExplorerPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const mountRef = useRef<HTMLDivElement | null>(null)
  const controlsRef = useRef<OrbitControls | null>(null)
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null)

  const [groundOpacity, setGroundOpacity] = useState(0.35)
  const [showSurface, setShowSurface] = useState(true)
  const [showBuildings, setShowBuildings] = useState(true)
  const [viewPreset, setViewPreset] = useState<'underground' | 'surface'>('underground')
  const [maxDepthFilter, setMaxDepthFilter] = useState(5.0)
  const [showUnknownDepth, setShowUnknownDepth] = useState(true)
  const [visibleTypes, setVisibleTypes] = useState<string[]>(ALL_UTILITIES)
  const [selected, setSelected] = useState<UndergroundAsset3D | null>(null)
  const [drawerAsset, setDrawerAsset] = useState<DrawerAssetData | null>(null)

  const { data, isLoading, error } = useQuery({
    queryKey: ['underground-3d'],
    queryFn: api.getUnderground3D,
  })

  // Deep-link ?asset=UID
  useEffect(() => {
    const uid = searchParams.get('asset')
    if (!uid || !data?.assets?.length) return
    const hit = data.assets.find((a) => a.asset_uid === uid)
    if (hit) {
      setSelected(hit)
      setDrawerAsset({
        ...hit,
        geometry_type: '3D Conduit',
      })
    }
  }, [searchParams, data])

  const filteredAssets = useMemo(() => {
    if (!data?.assets) return []
    return data.assets.filter((a) => {
      if (!visibleTypes.includes(a.utility_type)) return false
      if (!a.depth_known) return showUnknownDepth
      return (a.recorded_depth_m ?? 0) <= maxDepthFilter
    })
  }, [data, visibleTypes, maxDepthFilter, showUnknownDepth])

  // Build & manage Three.js 3D subsurface scene
  useEffect(() => {
    const container = mountRef.current
    if (!container || !data) return

    const width = container.clientWidth || 800
    const height = container.clientHeight || 580

    const scene = new THREE.Scene()
    scene.background = new THREE.Color('#060c18')
    scene.fog = new THREE.FogExp2('#060c18', 0.00055)

    const camera = new THREE.PerspectiveCamera(48, width / height, 1, 8000)
    if (viewPreset === 'surface') {
      camera.position.set(0, 620, 920)
    } else {
      camera.position.set(520, -140, 680)
    }
    cameraRef.current = camera

    const renderer = new THREE.WebGLRenderer({ antialias: true })
    renderer.setSize(width, height)
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    container.innerHTML = ''
    container.appendChild(renderer.domElement)

    const controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = true
    controls.dampingFactor = 0.07
    controls.target.set(0, -18, 0)
    controls.maxDistance = 3000
    controls.minDistance = 40
    controls.update()
    controlsRef.current = controls

    // Lighting
    scene.add(new THREE.AmbientLight(0xdbeafe, 0.72))
    const dirLight = new THREE.DirectionalLight(0xffffff, 0.95)
    dirLight.position.set(450, 700, 420)
    scene.add(dirLight)
    const rimLight = new THREE.DirectionalLight(0x22d3ee, 0.5)
    rimLight.position.set(-400, -250, -300)
    scene.add(rimLight)

    const spanX = Math.max(800, data.bounds.width_m + 300)
    const spanZ = Math.max(800, data.bounds.height_m + 300)

    // Vertical exaggeration for engineering clarity (1m depth = 16 scene units)
    const DEPTH_SCALE = 16.0

    // Translucent ground surface cutaway slab
    if (showSurface) {
      const groundGeom = new THREE.PlaneGeometry(spanX, spanZ)
      const groundMat = new THREE.MeshStandardMaterial({
        color: 0x0f1f36,
        transparent: true,
        opacity: groundOpacity,
        side: THREE.DoubleSide,
        depthWrite: groundOpacity > 0.75,
      })
      const groundMesh = new THREE.Mesh(groundGeom, groundMat)
      groundMesh.rotation.x = -Math.PI / 2
      groundMesh.position.y = 0
      scene.add(groundMesh)

      // Crisp street/datum grid at GL 0.0m
      const grid = new THREE.GridHelper(Math.max(spanX, spanZ), 28, 0x06b6d4, 0x1e3a5f)
      grid.position.y = 0.5
      ;(grid.material as THREE.Material).transparent = true
      ;(grid.material as THREE.Material).opacity = Math.max(0.2, groundOpacity)
      scene.add(grid)

      // Soil cutaway rim skirt (indicates subsurface zone)
      const skirtGeom = new THREE.BoxGeometry(spanX, 85, spanZ)
      const skirtEdges = new THREE.EdgesGeometry(skirtGeom)
      const skirtLines = new THREE.LineSegments(
        skirtEdges,
        new THREE.LineBasicMaterial({ color: 0x0ea5e9, transparent: true, opacity: 0.2 })
      )
      skirtLines.position.y = -42.5
      scene.add(skirtLines)
    }

    // Subtle schematic 3D city block buildings (purely contextual massing)
    if (showBuildings) {
      const bldgMat = new THREE.MeshStandardMaterial({
        color: 0x1e293b,
        transparent: true,
        opacity: Math.max(0.18, groundOpacity * 0.8),
        roughness: 0.7,
      })
      const bldgEdgeMat = new THREE.LineBasicMaterial({
        color: 0x38bdf8,
        transparent: true,
        opacity: 0.22,
      })
      const cols = 6
      const rows = 5
      for (let gx = 0; gx < cols; gx++) {
        for (let gz = 0; gz < rows; gz++) {
          if ((gx + gz) % 3 === 0) continue
          const bw = 95
          const bd = 75
          const bh = 35 + ((gx * 23 + gz * 37) % 65)
          const px = (gx - cols / 2 + 0.5) * 260
          const pz = (gz - rows / 2 + 0.5) * 240
          const geom = new THREE.BoxGeometry(bw, bh, bd)
          const mesh = new THREE.Mesh(geom, bldgMat)
          mesh.position.set(px, bh / 2, pz)
          scene.add(mesh)
          const wire = new THREE.LineSegments(new THREE.EdgesGeometry(geom), bldgEdgeMat)
          wire.position.copy(mesh.position)
          scene.add(wire)
        }
      }
    }

    // Render clickable 3D utility conduits
    const pickableMeshes: THREE.Mesh[] = []
    for (const asset of filteredAssets) {
      if (asset.local_coords.length < 2) continue
      const isSelected = selected?.asset_uid === asset.asset_uid
      // Unknown depth assets placed explicitly on floating schematic lane (+12m above ground) — never inventing burial depth!
      const yPos = asset.depth_known
        ? -Math.max(0.3, asset.recorded_depth_m ?? 0) * DEPTH_SCALE
        : 18

      const pts = asset.local_coords.map(([lx, ly]) => new THREE.Vector3(lx, yPos, -ly))
      const curve = new THREE.CatmullRomCurve3(pts)
      const radius = Math.min(7.5, Math.max(2.6, ((asset.diameter_mm || 200) / 100) * 1.4))
      const tubeGeom = new THREE.TubeGeometry(curve, 18, isSelected ? radius * 1.55 : radius, 8, false)
      const color = new THREE.Color(isSelected ? '#ffffff' : asset.color)

      const mat = asset.depth_known
        ? new THREE.MeshStandardMaterial({
            color,
            emissive: isSelected ? new THREE.Color(asset.color) : new THREE.Color(0x000000),
            emissiveIntensity: isSelected ? 0.75 : 0.15,
            roughness: 0.35,
            metalness: 0.25,
            transparent: asset.verification_status !== 'Verified',
            opacity: asset.verification_status === 'Verified' ? 0.98 : 0.72,
          })
        : new THREE.MeshBasicMaterial({
            color: isSelected ? 0xffffff : 0xf59e0b,
            wireframe: true,
            transparent: true,
            opacity: 0.75,
          })

      const mesh = new THREE.Mesh(tubeGeom, mat)
      mesh.userData = { asset }
      scene.add(mesh)
      pickableMeshes.push(mesh)
    }

    // Raycasting click handler
    const raycaster = new THREE.Raycaster()
    const pointer = new THREE.Vector2()
    const handlePointerDown = (evt: MouseEvent) => {
      const rect = renderer.domElement.getBoundingClientRect()
      pointer.x = ((evt.clientX - rect.left) / rect.width) * 2 - 1
      pointer.y = -((evt.clientY - rect.top) / rect.height) * 2 + 1
      raycaster.setFromCamera(pointer, camera)
      const hits = raycaster.intersectObjects(pickableMeshes, false)
      if (hits.length > 0) {
        const hitAsset = hits[0].object.userData.asset as UndergroundAsset3D
        setSelected(hitAsset)
        setDrawerAsset({
          ...hitAsset,
          geometry_type: hitAsset.depth_known ? '3D Pipe (Recorded Depth)' : 'Schematic (Depth Unknown)',
        })
      }
    }
    renderer.domElement.addEventListener('click', handlePointerDown)

    let rafId = 0
    const animate = () => {
      rafId = requestAnimationFrame(animate)
      controls.update()
      renderer.render(scene, camera)
    }
    animate()

    const handleResize = () => {
      if (!container) return
      const w = container.clientWidth
      const h = container.clientHeight
      camera.aspect = w / h
      camera.updateProjectionMatrix()
      renderer.setSize(w, h)
    }
    window.addEventListener('resize', handleResize)

    return () => {
      cancelAnimationFrame(rafId)
      window.removeEventListener('resize', handleResize)
      renderer.domElement.removeEventListener('click', handlePointerDown)
      controls.dispose()
      renderer.dispose()
    }
  }, [data, filteredAssets, groundOpacity, showSurface, showBuildings, viewPreset, selected?.asset_uid])

  const resetCamera = () => {
    if (!cameraRef.current || !controlsRef.current) return
    if (viewPreset === 'surface') {
      cameraRef.current.position.set(0, 620, 920)
    } else {
      cameraRef.current.position.set(520, -140, 680)
    }
    controlsRef.current.target.set(0, -18, 0)
    controlsRef.current.update()
  }

  const toggleType = (code: string) => {
    setVisibleTypes((prev) =>
      prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code]
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight flex items-center gap-2">
            <Box className="h-5 w-5 text-cyan-500" />
            Underground Explorer (3D Subsurface View)
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Interactive WebGL digital twin projected from PostGIS (`EPSG:{data?.metric_srid ?? 32643}`) · Vertical depth exaggerated for clarity
          </p>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={resetCamera}>
            <RotateCcw className="h-3.5 w-3.5" />
            Reset Camera
          </Button>
          <Button size="sm" onClick={() => navigate('/map')}>
            <Map className="h-3.5 w-3.5" />
            Switch to 2D Map
          </Button>
        </div>
      </div>

      <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-800 dark:text-amber-300 flex gap-2">
        <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5 text-amber-500" />
        <span>
          {data?.disclaimer ||
            'Records missing burial depth are rendered in amber wireframe ABOVE ground as schematic placeholders — depths are never invented.'}
        </span>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-4 gap-4">
        {/* 3D Canvas */}
        <div className="xl:col-span-3 relative">
          {isLoading ? (
            <div className="h-[600px] rounded-xl border border-slate-800 bg-[#060c18] flex items-center justify-center text-cyan-400 font-mono text-sm">
              Projecting PostGIS utility geometries into 3D space...
            </div>
          ) : error ? (
            <div className="h-[600px] rounded-xl border border-red-500/30 bg-red-500/10 flex items-center justify-center text-red-400 text-sm p-6">
              Failed to load 3D underground dataset: {(error as Error).message}
            </div>
          ) : (
            <div
              ref={mountRef}
              className="h-[600px] w-full rounded-xl overflow-hidden border border-cyan-500/25 bg-[#060c18]"
            />
          )}

          {/* Depth Legend Overlay */}
          <div className="pointer-events-none absolute left-4 bottom-4 rounded-lg border border-slate-700/80 bg-slate-950/85 px-3 py-2 text-[10px] font-mono text-slate-300 space-y-1">
            <div className="font-semibold text-cyan-400">Depth Legend (1:16 Vertical Scale)</div>
            <div>0.0 m — Ground Datum Grid</div>
            <div>-0.5 to -1.8 m — Telecom / Electricity / Gas</div>
            <div>-1.0 to -2.5 m — Water Mains</div>
            <div>-1.8 to -4.2 m — Sewer / Stormwater</div>
            <div className="text-amber-400">Dashed Amber (above) — Depth Unknown</div>
          </div>
        </div>

        {/* Control Side Panel */}
        <Card className="h-[600px] overflow-y-auto">
          <CardContent className="p-4 space-y-5 text-xs">
            <div>
              <div className="font-semibold mb-2 flex items-center gap-1.5">
                <Eye className="h-4 w-4 text-cyan-500" />
                View Mode
              </div>
              <div className="grid grid-cols-2 gap-1.5">
                <Button
                  size="sm"
                  variant={viewPreset === 'underground' ? 'primary' : 'outline'}
                  onClick={() => setViewPreset('underground')}
                >
                  Underground
                </Button>
                <Button
                  size="sm"
                  variant={viewPreset === 'surface' ? 'primary' : 'outline'}
                  onClick={() => setViewPreset('surface')}
                >
                  Surface
                </Button>
              </div>
            </div>

            <div className="space-y-2">
              <div className="flex justify-between font-medium">
                <span>Ground Opacity</span>
                <span className="font-mono text-cyan-500">{Math.round(groundOpacity * 100)}%</span>
              </div>
              <input
                type="range"
                min={0}
                max={1}
                step={0.05}
                value={groundOpacity}
                onChange={(e) => setGroundOpacity(Number(e.target.value))}
                className="w-full accent-cyan-500"
              />
            </div>

            <div className="space-y-2">
              <div className="flex justify-between font-medium">
                <span>Max Depth Filter</span>
                <span className="font-mono text-cyan-500">{maxDepthFilter.toFixed(1)} m</span>
              </div>
              <input
                type="range"
                min={0.5}
                max={Math.max(5.0, data?.max_recorded_depth_m ?? 5.0)}
                step={0.2}
                value={maxDepthFilter}
                onChange={(e) => setMaxDepthFilter(Number(e.target.value))}
                className="w-full accent-cyan-500"
              />
            </div>

            <div className="space-y-2 border-t border-slate-100 dark:border-slate-800 pt-3">
              <label className="flex items-center justify-between cursor-pointer">
                <span>Show Ground Surface</span>
                <input
                  type="checkbox"
                  checked={showSurface}
                  onChange={(e) => setShowSurface(e.target.checked)}
                  className="accent-cyan-500"
                />
              </label>
              <label className="flex items-center justify-between cursor-pointer">
                <span>Show Context Buildings</span>
                <input
                  type="checkbox"
                  checked={showBuildings}
                  onChange={(e) => setShowBuildings(e.target.checked)}
                  className="accent-cyan-500"
                />
              </label>
              <label className="flex items-center justify-between cursor-pointer">
                <span className="text-amber-500">Show Unknown Depth ({data?.unknown_depth_count ?? 0})</span>
                <input
                  type="checkbox"
                  checked={showUnknownDepth}
                  onChange={(e) => setShowUnknownDepth(e.target.checked)}
                  className="accent-amber-500"
                />
              </label>
            </div>

            <div className="space-y-2 border-t border-slate-100 dark:border-slate-800 pt-3">
              <div className="font-semibold">Utility Layers</div>
              <div className="space-y-1.5">
                {ALL_UTILITIES.map((code) => (
                  <label key={code} className="flex items-center justify-between cursor-pointer">
                    <span className="flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: UTILITY_COLORS[code] }}
                      />
                      {UTILITY_LABELS[code]}
                    </span>
                    <input
                      type="checkbox"
                      checked={visibleTypes.includes(code)}
                      onChange={() => toggleType(code)}
                      className="accent-cyan-500"
                    />
                  </label>
                ))}
              </div>
            </div>

            <div className="rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/60 p-2.5 text-[11px] font-mono text-slate-400">
              Showing {filteredAssets.length} / {data?.total_assets ?? 0} conduits. Drag to rotate,
              scroll to zoom, right-drag to pan, click pipe to inspect.
            </div>
          </CardContent>
        </Card>
      </div>

      <AssetDetailDrawer asset={drawerAsset} onClose={() => setDrawerAsset(null)} />
    </div>
  )
}
