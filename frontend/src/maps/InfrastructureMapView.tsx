import { useEffect, useRef, useState } from 'react'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { UNCERTAINTY_COLORS, UTILITY_COLORS } from '@/lib/utils'

export type MapBasemapMode = 'street' | 'satellite' | 'underground'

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
  updated_at?: string | null
}

const DEFAULT_CENTER: [number, number] = [77.5946, 12.9716]
const STREET_STYLE =
  import.meta.env.VITE_MAP_STREET_STYLE ||
  'https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json'
const UNDERGROUND_STYLE =
  import.meta.env.VITE_MAP_DARK_STYLE ||
  'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json'
const SATELLITE_TILES =
  import.meta.env.VITE_MAP_SATELLITE_URL ||
  'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'

function buildSatelliteStyle(): maplibregl.StyleSpecification {
  return {
    version: 8,
    sources: {
      'esri-satellite': {
        type: 'raster',
        tiles: [SATELLITE_TILES],
        tileSize: 256,
        attribution: 'Imagery © Esri, Maxar, Earthstar Geographics',
      },
    },
    layers: [{ id: 'satellite-layer', type: 'raster', source: 'esri-satellite' }],
  }
}

const EMPTY_FC: GeoJSON.FeatureCollection = { type: 'FeatureCollection', features: [] }

export function InfrastructureMapView({
  features,
  excavations,
  mapMode = 'street',
  styleBy = 'utility',
  drawingMode = false,
  drawnPoints = [],
  measurePoints = [],
  transectPoints = [],
  highlightAssetUids = [],
  flyToCoord = null,
  onSelectFeature,
  onMapClickCoord,
  heightClass = 'h-[580px]',
  compact = false,
}: {
  features?: GeoJSON.FeatureCollection
  excavations?: GeoJSON.FeatureCollection
  mapMode?: MapBasemapMode
  styleBy?: 'utility' | 'uncertainty'
  drawingMode?: boolean
  drawnPoints?: [number, number][]
  measurePoints?: [number, number][]
  transectPoints?: [number, number][]
  highlightAssetUids?: string[]
  flyToCoord?: { lon: number; lat: number; zoom?: number } | null
  onSelectFeature?: (props: MapFeatureProps) => void
  onMapClickCoord?: (coord: [number, number]) => void
  heightClass?: string
  compact?: boolean
}) {
  const containerRef = useRef<HTMLDivElement | null>(null)
  const mapRef = useRef<maplibregl.Map | null>(null)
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
    const styleSpec =
      mapMode === 'satellite'
        ? buildSatelliteStyle()
        : mapMode === 'underground'
        ? UNDERGROUND_STYLE
        : STREET_STYLE

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: styleSpec,
      center: DEFAULT_CENTER,
      zoom: compact ? 13.6 : 14.5,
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
          paint: { 'fill-color': '#f97316', 'fill-opacity': 0.22 },
        })
        map.addLayer({
          id: 'excavations-outline',
          type: 'line',
          source: 'excavations',
          paint: { 'line-color': '#ea580c', 'line-width': 2.2, 'line-dasharray': [3, 2] },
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
            'line-color': mapMode === 'underground' ? '#000000' : '#0f172a',
            'line-width': mapMode === 'underground' ? 7 : 5.5,
            'line-opacity': mapMode === 'underground' ? 0.55 : 0.25,
          },
        })
        map.addLayer({
          id: 'utilities-lines',
          type: 'line',
          source: 'utilities',
          layout: { 'line-cap': 'round', 'line-join': 'round' },
          paint: {
            'line-color': ['get', 'color'],
            'line-width': mapMode === 'underground' ? 4.2 : 3.4,
            'line-opacity': 0.94,
          },
        })
        map.addLayer({
          id: 'utilities-highlight',
          type: 'line',
          source: 'utilities',
          filter: ['in', ['get', 'asset_uid'], ['literal', []]],
          paint: {
            'line-color': '#fb7185',
            'line-width': 7.5,
            'line-opacity': 0.98,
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

      if (!map.getSource('measure-layer')) {
        map.addSource('measure-layer', { type: 'geojson', data: EMPTY_FC })
        map.addLayer({
          id: 'measure-line',
          type: 'line',
          source: 'measure-layer',
          paint: { 'line-color': '#facc15', 'line-width': 2.8, 'line-dasharray': [2, 2] },
        })
        map.addLayer({
          id: 'measure-points',
          type: 'circle',
          source: 'measure-layer',
          filter: ['==', ['geometry-type'], 'Point'],
          paint: { 'circle-radius': 4.5, 'circle-color': '#facc15', 'circle-stroke-color': '#0f172a', 'circle-stroke-width': 1.5 },
        })
      }

      if (!map.getSource('transect-layer')) {
        map.addSource('transect-layer', { type: 'geojson', data: EMPTY_FC })
        map.addLayer({
          id: 'transect-line',
          type: 'line',
          source: 'transect-layer',
          paint: { 'line-color': '#ec4899', 'line-width': 3.2 },
        })
        map.addLayer({
          id: 'transect-points',
          type: 'circle',
          source: 'transect-layer',
          filter: ['==', ['geometry-type'], 'Point'],
          paint: { 'circle-radius': 5.5, 'circle-color': '#ec4899', 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 2 },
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
        onSelectRef.current?.(hits[0].properties as unknown as MapFeatureProps)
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
  }, [mapMode, compact])

  useEffect(() => {
    if (!mapRef.current) return
    mapRef.current.getCanvas().style.cursor = drawingMode ? 'crosshair' : ''
  }, [drawingMode])

  useEffect(() => {
    if (!mapRef.current || !flyToCoord) return
    mapRef.current.flyTo({
      center: [flyToCoord.lon, flyToCoord.lat],
      zoom: flyToCoord.zoom ?? 16,
      duration: 900,
    })
  }, [flyToCoord])

  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady) return
    ;(map.getSource('utilities') as maplibregl.GeoJSONSource | undefined)?.setData(
      features || EMPTY_FC
    )
  }, [features, mapReady])

  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady) return
    ;(map.getSource('excavations') as maplibregl.GeoJSONSource | undefined)?.setData(
      excavations || EMPTY_FC
    )
  }, [excavations, mapReady])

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

  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady || !map.getLayer('utilities-highlight')) return
    map.setFilter('utilities-highlight', [
      'in',
      ['get', 'asset_uid'],
      ['literal', highlightAssetUids],
    ])
  }, [highlightAssetUids, mapReady])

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
          coordinates: drawnPoints.length >= 3 ? [...drawnPoints, drawnPoints[0]] : drawnPoints,
        },
        properties: {},
      })
    }
    if (drawnPoints.length >= 3) {
      feats.push({
        type: 'Feature',
        geometry: { type: 'Polygon', coordinates: [[...drawnPoints, drawnPoints[0]]] },
        properties: {},
      })
    }
    src.setData({ type: 'FeatureCollection', features: feats })
  }, [drawnPoints, mapReady])

  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady) return
    const src = map.getSource('measure-layer') as maplibregl.GeoJSONSource | undefined
    if (!src) return
    const feats: GeoJSON.Feature[] = measurePoints.map((pt) => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: pt },
      properties: {},
    }))
    if (measurePoints.length >= 2) {
      feats.push({
        type: 'Feature',
        geometry: { type: 'LineString', coordinates: measurePoints },
        properties: {},
      })
    }
    src.setData({ type: 'FeatureCollection', features: feats })
  }, [measurePoints, mapReady])

  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady) return
    const src = map.getSource('transect-layer') as maplibregl.GeoJSONSource | undefined
    if (!src) return
    const feats: GeoJSON.Feature[] = transectPoints.map((pt) => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: pt },
      properties: {},
    }))
    if (transectPoints.length >= 2) {
      feats.push({
        type: 'Feature',
        geometry: { type: 'LineString', coordinates: transectPoints },
        properties: {},
      })
    }
    src.setData({ type: 'FeatureCollection', features: feats })
  }, [transectPoints, mapReady])

  return (
    <div
      ref={containerRef}
      className={`w-full overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800 ${heightClass}`}
    />
  )
}
