import { Badge } from '@/components/ui'
import { UTILITY_COLORS } from '@/lib/utils'

export function VerificationBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    Verified: 'bg-emerald-500/15 text-emerald-700 border-emerald-500/30 dark:text-emerald-300',
    Approximate: 'bg-blue-500/15 text-blue-700 border-blue-500/30 dark:text-blue-300',
    Unverified: 'bg-amber-500/15 text-amber-700 border-amber-500/30 dark:text-amber-300',
    Conflicting: 'bg-red-500/15 text-red-700 border-red-500/30 dark:text-red-300',
    Unknown: 'bg-slate-500/15 text-slate-700 border-slate-500/30 dark:text-slate-300',
  }
  return <Badge className={styles[status] || styles.Unknown}>{status}</Badge>
}

export function SeverityBadge({ severity }: { severity: string }) {
  const styles: Record<string, string> = {
    Critical: 'bg-red-500/15 text-red-700 border-red-500/35 dark:text-red-300',
    High: 'bg-orange-500/15 text-orange-700 border-orange-500/35 dark:text-orange-300',
    Medium: 'bg-amber-500/15 text-amber-700 border-amber-500/35 dark:text-amber-300',
    Low: 'bg-sky-500/15 text-sky-700 border-sky-500/35 dark:text-sky-300',
  }
  return <Badge className={styles[severity] || styles.Low}>{severity}</Badge>
}

export function UtilityBadge({ code, name }: { code: string; name?: string }) {
  const color = UTILITY_COLORS[code.toLowerCase()] || '#94a3b8'
  return (
    <Badge
      className="border-slate-300/60 dark:border-slate-700/80 bg-slate-100/70 dark:bg-slate-800/70 text-slate-800 dark:text-slate-200"
    >
      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: color }} />
      {name || code}
    </Badge>
  )
}

export function PriorityBadge({ category, score }: { category: string; score?: number }) {
  const styles: Record<string, string> = {
    Critical: 'bg-red-500/15 text-red-700 border-red-500/35 dark:text-red-300',
    High: 'bg-orange-500/15 text-orange-700 border-orange-500/35 dark:text-orange-300',
    Medium: 'bg-amber-500/15 text-amber-700 border-amber-500/35 dark:text-amber-300',
    Low: 'bg-emerald-500/15 text-emerald-700 border-emerald-500/35 dark:text-emerald-300',
  }
  return (
    <Badge className={styles[category] || styles.Medium}>
      {category}
      {score !== undefined ? ` · ${score.toFixed(1)}` : ''}
    </Badge>
  )
}
