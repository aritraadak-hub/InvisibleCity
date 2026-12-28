import type { CrossSectionResponse, CrossSectionUtility } from '@/types'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui'
import { ShieldAlert, X } from 'lucide-react'

export function CrossSectionPanel({
  data,
  selectedUid,
  onSelectUtility,
  onClose,
}: {
  data: CrossSectionResponse
  selectedUid?: string | null
  onSelectUtility: (u: CrossSectionUtility) => void
  onClose: () => void
}) {
  const width = 760
  const height = 270
  const padL = 56
  const padR = 24
  const padT = 38
  const padB = 42
  const innerW = width - padL - padR
  const innerH = height - padT - padB

  const maxDepth = Math.max(
    4.5,
    ...data.utilities.map((u) => (u.recorded_depth_m ?? 0) + 0.8)
  )
  const totalLen = Math.max(1, data.transect_length_m)

  const xOf = (chainage: number) => padL + (chainage / totalLen) * innerW
  const yOf = (depth: number) => padT + (depth / maxDepth) * innerH

  return (
    <Card className="border-pink-500/30">
      <CardHeader className="py-3">
        <div>
          <CardTitle className="flex items-center gap-2 text-sm">
            Underground Cross-Section Profile
            <span className="font-mono text-xs text-pink-500">
              {data.transect_length_m.toFixed(1)} m transect · {data.count} record(s)
            </span>
          </CardTitle>
          <p className="text-[11px] text-slate-400">
            Click any pipe symbol to highlight it on the map. Dashed circles indicate approximate/unverified depth; top amber lane denotes unknown depth (not invented).
          </p>
        </div>
        <button onClick={onClose} className="text-slate-400 hover:text-white p-1 cursor-pointer">
          <X className="h-4 w-4" />
        </button>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-950 p-2">
          <svg viewBox={`0 0 ${width} ${height}`} className="w-full min-w-[600px] h-64">
            {/* Soil gradient backdrop */}
            <defs>
              <linearGradient id="ic-soil" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#1e293b" />
                <stop offset="100%" stopColor="#0f172a" />
              </linearGradient>
            </defs>
            <rect x={padL} y={padT} width={innerW} height={innerH} fill="url(#ic-soil)" />

            {/* Depth grid lines */}
            {Array.from({ length: Math.ceil(maxDepth) + 1 }).map((_, d) => {
              if (d > maxDepth) return null
              const y = yOf(d)
              return (
                <g key={d}>
                  <line
                    x1={padL}
                    x2={width - padR}
                    y1={y}
                    y2={y}
                    stroke={d === 0 ? '#22d3ee' : 'rgba(148,163,184,0.2)'}
                    strokeWidth={d === 0 ? 2.4 : 1}
                    strokeDasharray={d === 0 ? undefined : '4 4'}
                  />
                  <text
                    x={padL - 8}
                    y={y + 4}
                    textAnchor="end"
                    fill={d === 0 ? '#22d3ee' : '#94a3b8'}
                    fontSize="10"
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {d === 0 ? 'GL 0m' : `-${d}m`}
                  </text>
                </g>
              )
            })}

            {/* Ground surface label */}
            <text
              x={padL + 8}
              y={padT - 10}
              fill="#22d3ee"
              fontSize="10"
              fontFamily="JetBrains Mono, monospace"
            >
              GROUND SURFACE REFERENCE (0.0 m)
            </text>

            {/* Horizontal distance ticks */}
            {[0, 0.25, 0.5, 0.75, 1].map((t) => {
              const ch = t * totalLen
              const x = xOf(ch)
              return (
                <g key={t}>
                  <line x1={x} x2={x} y1={padT + innerH} y2={padT + innerH + 6} stroke="#64748b" />
                  <text
                    x={x}
                    y={height - 14}
                    textAnchor="middle"
                    fill="#94a3b8"
                    fontSize="10"
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {ch.toFixed(0)} m
                  </text>
                </g>
              )
            })}

            {/* Utility pipe cross sections */}
            {data.utilities.map((u) => {
              const cx = xOf(u.chainage_m)
              const unknown = u.depth_classification === 'unknown'
              const cy = unknown ? padT - 20 : yOf(u.recorded_depth_m ?? 0)
              const r = Math.min(13, Math.max(5.5, ((u.diameter_mm || 150) / 1000) * 18))
              const isSelected = selectedUid === u.asset_uid

              return (
                <g
                  key={u.asset_uid}
                  onClick={() => onSelectUtility(u)}
                  style={{ cursor: 'pointer' }}
                >
                  {isSelected && (
                    <circle cx={cx} cy={cy} r={r + 5} fill="none" stroke="#ffffff" strokeWidth="2" />
                  )}
                  <circle
                    cx={cx}
                    cy={cy}
                    r={r}
                    fill={unknown ? 'transparent' : u.color}
                    fillOpacity={u.depth_classification === 'measured' ? 0.92 : 0.45}
                    stroke={unknown ? '#f59e0b' : u.color}
                    strokeWidth={u.depth_classification === 'measured' ? 2 : 2}
                    strokeDasharray={u.depth_classification === 'measured' ? undefined : '3 2'}
                  />
                  {unknown && (
                    <text
                      x={cx}
                      y={cy + 3.5}
                      textAnchor="middle"
                      fill="#f59e0b"
                      fontSize="9"
                      fontWeight="bold"
                    >
                      ?
                    </text>
                  )}
                  <text
                    x={cx}
                    y={unknown ? cy - r - 4 : cy + r + 11}
                    textAnchor="middle"
                    fill="#e2e8f0"
                    fontSize="8.5"
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {u.asset_uid.replace('SYN-', '')}
                  </text>
                </g>
              )
            })}
          </svg>
        </div>

        {/* Legend & table */}
        <div className="flex flex-wrap gap-4 text-[10px] font-mono text-slate-400">
          <span className="flex items-center gap-1.5">
            <span className="h-3 w-3 rounded-full bg-cyan-500 border border-cyan-300" />
            Measured / Verified depth
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-3 w-3 rounded-full bg-cyan-500/40 border border-dashed border-cyan-300" />
            Approximate / Unverified depth
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-3 w-3 rounded-full border border-dashed border-amber-400 text-amber-400 flex items-center justify-center text-[8px]">
              ?
            </span>
            Unknown depth (schematic — not invented)
          </span>
        </div>

        <div className="rounded-lg border border-orange-500/30 bg-orange-500/10 p-2.5 flex gap-2 text-[11px] text-orange-300">
          <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5 text-orange-400" />
          <span>{data.safety_warning}</span>
        </div>
      </CardContent>
    </Card>
  )
}
