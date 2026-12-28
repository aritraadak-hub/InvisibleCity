import { useEffect, useRef, useState } from 'react'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { useTheme } from '@/hooks/useTheme'
import { UNCERTAINTY_COLORS, UTILITY_COLORS } from '@/lib/utils'

export interface MapFeatureProps {
  id: number
  asset_uid: string
  name: string
  utility_type: string
  utility_name: string
  color: string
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
  open_issue_count?: number
  is_synthetic?: boolean
}

const DEFAULT_CENTER: [number, number] = [77.5946, 12.9716]
const LIGHT_STYLE =
  import.meta.env.VITE_MAP_LIGHT_STYLE ||
  'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json'
const DARK_STYLE =
  import.meta.env.VITE_MAP_DARK_STYLE ||
  'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json'

const EMPTY_FC: GeoJSON.FeatureCollection = { type: 'FeatureCollection', features: [] }

export function InfrastructureMapView({
  features,
  excavations,
  styleBy = 'utility',
  drawingMode = false,
  drawnPoints = [],
  highlightAssetUids = [],
  onSelectFeature,
  onMapClickCoord,
  heightClass = 'h-[580px]',
  compact = false,
}: {
  features?: GeoJSON.FeatureCollection
  excavations?: GeoJSON.FeatureCollection
  styleBy?: 'utility' | 'uncertainty'
  drawingMode?: boolean
  drawnPoints?: [number, number][]
  highlightAssetUids?: string[]
  onSelectFeature?: (props: MapFeatureProps) => void
  onMapClickCoord?: (coord: [number, number]) => void
  heightClass?: string
  compact?: boolean
}) {
  const containerRef = useRef<HTMLDivElement | null>(null)
  const mapRef = useRef<maplibregl.Map | null>(null)
  const { theme } = useTheme()
  const [mapReady, setMapReady] = useState(false)

  const onSelectRef = useRef(onSelectFeature)
  onSelectRef.current = onSelectFeature
  const onClickCoordRef = useRef(onMapClickCoord)
  onClickCoordRef.current = onMapClickCoord
  const drawingModeRef = useRef(drawingMode)
  drawingModeRef.current = drawingMode

  // Initialize MapLibre instance
  useEffect(() => {
    if (!containerRef.current) return
    const map = new maplibregl.Map({
      container: containerRef.current,
      style: theme === 'dark' ? DARK_STYLE : LIGHT_STYLE,
      center: DEFAULT_CENTER,
      zoom: compact ? 13.4 : 14.3,
      attributionControl: { compact: true },
    })

    if (!compact) {
      map.addControl(new maplibregl.NavigationControl(), 'top-right')
      map.addControl(new maplibregl.FullscreenControl(), 'top-right')
      map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-right')
    }

    const setupLayers = () => {
      if (!map.getSource('excavations')) {
        map.addSource('excavations', { type: 'geojson', data: EMPTY_FC })
        map.addLayer({
          id: 'excavations-fill',
          type: 'fill',
          source: 'excavations',
          paint: {
            'fill-color': '#f97316',
            'fill-opacity': 0.22,
          },
        })
        map.addLayer({
          id: 'excavations-outline',
          type: 'line',
          source: 'excavations',
          paint: {
            'line-color': '#ea580c',
            'line-width': 2.2,
            'line-dasharray': [3, 2],
          },
        })
      }

      if (!map.getSource('utilities')) {
        map.addSource('utilities', { type: 'geojson', data: EMPTY_FC })
        map.addLayer({
          id: 'utilities-lines-casing',
          type: 'line',
          source: 'utilities',
          layout: { 'line-cap': 'round', 'line-join': 'round' },
          paint: {
            'line-color': '#020617',
            'line-width': 6,
            'line-opacity': 0.28,
          },
        })
        map.addLayer({
          id: 'utilities-lines',
          type: 'line',
          source: 'utilities',
          layout: { 'line-cap': 'round', 'line-join': 'round' },
          paint: {
            'line-color': ['get', 'color'],
            'line-width': 3.5,
            'line-opacity': 0.92,
          },
        })
        map.addLayer({
          id: 'utilities-highlight',
          type: 'line',
          source: 'utilities',
          filter: ['in', ['get', 'asset_uid'], ['literal', []]],
          paint: {
            'line-color': '#fb7185',
            'line-width': 6.5,
            'line-opacity': 0.95,
          },
        })
        map.addLayer({
          id: 'utilities-points',
          type: 'circle',
          source: 'utilities',
          filter: ['==', ['geometry-type'], 'Point'],
          paint: {
            'circle-radius': 6,
            'circle-color': ['get', 'color'],
            'circle-stroke-width': 2,
            'circle-stroke-color': '#ffffff',
          },
        })
      }

      if (!map.getSource('draw-preview')) {
        map.addSource('draw-preview', { type: 'geojson', data: EMPTY_FC })
        map.addLayer({
          id: 'draw-preview-fill',
          type: 'fill',
          source: 'draw-preview',
          filter: ['==', ['geometry-type'], 'Polygon'],
          paint: { 'fill-color': '#06b6d4', 'fill-opacity': 0.28 },
        })
        map.addLayer({
          id: 'draw-preview-line',
          type: 'line',
          source: 'draw-preview',
          paint: { 'line-color': '#06b6d4', 'line-width': 2.5 },
        })
        map.addLayer({
          id: 'draw-preview-points',
          type: 'circle',
          source: 'draw-preview',
          filter: ['==', ['geometry-type'], 'Point'],
          paint: {
            'circle-radius': 5,
            'circle-color': '#06b6d4',
            'circle-stroke-color': '#ffffff',
            'circle-stroke-width': 2,
          },
        })
      }
      setMapReady(true)
    }

    map.on('load', setupLayers)

    map.on('click', (e) => {
      if (drawingModeRef.current && onClickCoordRef.current) {
        onClickCoordRef.current([
          Number(e.lngLat.lng.toFixed(6)),
          Number(e.lngLat.lat.toFixed(6)),
        ])
        return
      }
      const hits = map.queryRenderedFeatures(e.point, {
        layers: ['utilities-lines', 'utilities-points'],
      })
      if (hits.length > 0 && hits[0].properties) {
        const props = hits[0].properties as unknown as MapFeatureProps
        if (onSelectRef.current) onSelectRef.current(props)
      }
    })

    map.on('mouseenter', 'utilities-lines', () => {
      if (!drawingModeRef.current) map.getCanvas().style.cursor = 'pointer'
    })
    map.on('mouseleave', 'utilities-lines', () => {
      map.getCanvas().style.cursor = drawingModeRef.current ? 'crosshair' : ''
    })

    mapRef.current = map
    return () => {
      setMapReady(false)
      map.remove()
      mapRef.current = null
    }
  }, [theme, compact])

  // Cursor feedback in drawing mode
  useEffect(() => {
    if (!mapRef.current) return
    mapRef.current.getCanvas().style.cursor = drawingMode ? 'crosshair' : ''
  }, [drawingMode])

  // Sync GeoJSON data
  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady) return
    const src = map.getSource('utilities') as maplibregl.GeoJSONSource | undefined
    if (src) src.setData(features || EMPTY_FC)
  }, [features, mapReady])

  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady) return
    const src = map.getSource('excavations') as maplibregl.GeoJSONSource | undefined
    if (src) src.setData(excavations || EMPTY_FC)
  }, [excavations, mapReady])

  // Sync styling mode (utility color vs uncertainty status color + dash pattern)
  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady || !map.getLayer('utilities-lines')) return
    if (styleBy === 'uncertainty') {
      map.setPaintProperty('utilities-lines', 'line-color', [
        'match',
        ['get', 'verification_status'],
        'Verified', UNCERTAINTY_COLORS.Verified,
        'Approximate', UNCERTAINTY_COLORS.Approximate,
        'Conflicting', UNCERTAINTY_COLORS.Conflicting,
        'Unverified', UNCERTAINTY_COLORS.Unverified,
        'Unknown', UNCERTAINTY_COLORS.Unknown,
        '#94a3b8',
      ])
      map.setPaintProperty('utilities-lines', 'line-dasharray', [2, 1])
    } else {
      map.setPaintProperty('utilities-lines', 'line-color', [
        'match',
        ['get', 'utility_type'],
        'water', UTILITY_COLORS.water,
        'sewer', UTILITY_COLORS.sewer,
        'stormwater', UTILITY_COLORS.stormwater,
        'electricity', UTILITY_COLORS.electricity,
        'telecom', UTILITY_COLORS.telecom,
        UTILITY_COLORS.other,
      ])
      map.setPaintProperty('utilities-lines', 'line-dasharray', [1, 0])
    }
  }, [styleBy, mapReady])

  // Sync conflict highlight filter
  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady || !map.getLayer('utilities-highlight')) return
    map.setFilter('utilities-highlight', [
      'in',
      ['get', 'asset_uid'],
      ['literal', highlightAssetUids],
    ])
  }, [highlightAssetUids, mapReady])

  // Sync polygon draw preview
  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady) return
    const src = map.getSource('draw-preview') as maplibregl.GeoJSONSource | undefined
    if (!src) return
    const feats: GeoJSON.Feature[] = drawnPoints.map((pt) => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: pt },
      properties: {},
    }))
    if (drawnPoints.length >= 2) {
      feats.push({
        type: 'Feature',
        geometry: {
          type: 'LineString',
          coordinates:
            drawnPoints.length >= 3 ? [...drawnPoints, drawnPoints[0]] : drawnPoints,
        },
        properties: {},
      })
    }
    if (drawnPoints.length >= 3) {
      feats.push({
        type: 'Feature',
        geometry: {
          type: 'Polygon',
          coordinates: [[...drawnPoints, drawnPoints[0]]],
        },
        properties: {},
      })
    }
    src.setData({ type: 'FeatureCollection', features: feats })
  }, [drawnPoints, mapReady])

  return (
    <div
      ref={containerRef}
      className={`w-full overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800 ${heightClass}`}
    />
  )
}
