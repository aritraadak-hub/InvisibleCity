import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatDate(value?: string | null): string {
  if (!value) return '—'
  const dt = new Date(value)
  if (Number.isNaN(dt.getTime())) return value
  return dt.toLocaleDateString('en-IN', {
    year: 'numeric',
    month: 'short',
    day: '2-digit',
  })
}

export function formatDateTime(value?: string | null): string {
  if (!value) return '—'
  const dt = new Date(value)
  if (Number.isNaN(dt.getTime())) return value
  return dt.toLocaleString('en-IN', {
    year: 'numeric',
    month: 'short',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export const UTILITY_COLORS: Record<string, string> = {
  water: '#06b6d4',
  sewer: '#a855f7',
  stormwater: '#3b82f6',
  electricity: '#f59e0b',
  telecom: '#10b981',
  other: '#94a3b8',
}

export const UTILITY_LABELS: Record<string, string> = {
  water: 'Water',
  sewer: 'Sewer',
  stormwater: 'Stormwater',
  electricity: 'Electricity',
  telecom: 'Telecommunications',
  other: 'Other Utilities',
}

export const UNCERTAINTY_COLORS: Record<string, string> = {
  Verified: '#10b981',
  Approximate: '#3b82f6',
  Conflicting: '#ef4444',
  Unverified: '#f59e0b',
  Unknown: '#64748b',
}

export const SAFETY_WARNING =
  'No conflicts found in available records does not confirm that underground utilities are absent. Professional utility locating, owner notification, permits and approved excavation procedures remain necessary.'
