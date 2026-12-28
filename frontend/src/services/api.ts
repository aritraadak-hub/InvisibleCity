import type {
  AssetEvidence,
  AuditEvent,
  DashboardSummary,
  DatabaseHealth,
  DataQualityIssue,
  DataSource,
  ExcavationAssessment,
  InspectionPriorityItem,
  InspectionTask,
  NotificationItem,
  PaginatedAssets,
  ReportRecord,
  ScoringConfig,
  TokenResponse,
  Underground3DResponse,
  CrossSectionResponse,
  User,
  UtilityAsset,
  UtilityType,
} from '@/types'

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') || 'http://localhost:8000'

const TOKEN_STORAGE_KEY = 'invisiblecity_access_token'

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY) || sessionStorage.getItem(TOKEN_STORAGE_KEY)
}

export function setStoredToken(token: string | null, remember = true): void {
  localStorage.removeItem(TOKEN_STORAGE_KEY)
  sessionStorage.removeItem(TOKEN_STORAGE_KEY)
  if (token) {
    if (remember) localStorage.setItem(TOKEN_STORAGE_KEY, token)
    else sessionStorage.setItem(TOKEN_STORAGE_KEY, token)
  }
}

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken()
  const headers = new Headers(options.headers || {})
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const res = await fetch(`${API_BASE_URL}${path}`, { ...options, headers })
  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const data = await res.json()
      if (data?.detail) detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
    } catch {
      // ignore json parse error
    }
    throw new ApiError(detail, res.status)
  }
  return (await res.json()) as T
}

async function downloadBlob(path: string, options: RequestInit = {}): Promise<{ blob: Blob; filename: string }> {
  const token = getStoredToken()
  const headers = new Headers(options.headers || {})
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const res = await fetch(`${API_BASE_URL}${path}`, { ...options, headers })
  if (!res.ok) {
    let detail = `Download failed (${res.status})`
    try {
      const data = await res.json()
      if (data?.detail) detail = data.detail
    } catch {
      // ignore
    }
    throw new ApiError(detail, res.status)
  }
  const cd = res.headers.get('Content-Disposition') || ''
  const match = cd.match(/filename="?([^"]+)"?/)
  const filename = match ? match[1] : 'invisiblecity-report'
  const blob = await res.blob()
  return { blob, filename }
}

export function triggerBrowserDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

export const api = {
  // Health
  getDbHealth: () => request<DatabaseHealth>('/api/v1/health/db'),

  // Auth
  login: (email: string, password: string, remember_me = false) =>
    request<TokenResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password, remember_me }),
    }),
  register: (payload: { email: string; full_name: string; password: string; organization: string }) =>
    request<TokenResponse>('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  me: () => request<User>('/api/v1/auth/me'),

  // Dashboard
  getDashboardSummary: () => request<DashboardSummary>('/api/v1/dashboard/summary'),

  // Map
  getMapFeatures: (params: { utilityTypes?: string[]; verificationStatus?: string; search?: string }) => {
    const qs = new URLSearchParams()
    if (params.utilityTypes?.length) qs.set('utility_types', params.utilityTypes.join(','))
    if (params.verificationStatus && params.verificationStatus !== 'all')
      qs.set('verification_status', params.verificationStatus)
    if (params.search?.trim()) qs.set('search', params.search.trim())
    const suffix = qs.toString() ? `?${qs.toString()}` : ''
    return request<GeoJSON.FeatureCollection & { count: number; is_synthetic_notice: string }>(
      `/api/v1/map/features${suffix}`
    )
  },
  getMapExcavations: () => request<GeoJSON.FeatureCollection>('/api/v1/map/excavations'),
  getUnderground3D: () => request<Underground3DResponse>('/api/v1/map/underground'),
  computeCrossSection: (line_geojson: GeoJSON.LineString, buffer_m = 8.0) =>
    request<CrossSectionResponse>('/api/v1/map/cross-section', {
      method: 'POST',
      body: JSON.stringify({ line_geojson, buffer_m }),
    }),
  searchPlace: async (query: string) => {
    const res = await fetch(
      `https://nominatim.openstreetmap.org/search?format=json&limit=5&q=${encodeURIComponent(query)}`
    )
    if (!res.ok) return []
    return (await res.json()) as {
      display_name: string
      lat: string
      lon: string
    }[]
  },

  // Assets
  getUtilityTypes: () => request<UtilityType[]>('/api/v1/assets/types'),
  getAssets: (params: {
    page?: number
    page_size?: number
    search?: string
    utility_type?: string
    verification_status?: string
    missing_depth?: boolean
  }) => {
    const qs = new URLSearchParams()
    qs.set('page', String(params.page || 1))
    qs.set('page_size', String(params.page_size || 20))
    if (params.search?.trim()) qs.set('search', params.search.trim())
    if (params.utility_type && params.utility_type !== 'all') qs.set('utility_type', params.utility_type)
    if (params.verification_status && params.verification_status !== 'all')
      qs.set('verification_status', params.verification_status)
    if (params.missing_depth) qs.set('missing_depth', 'true')
    return request<PaginatedAssets>(`/api/v1/assets?${qs.toString()}`)
  },
  getAssetEvidence: (assetId: number) => request<AssetEvidence[]>(`/api/v1/assets/${assetId}/evidence`),
  createAsset: (payload: Record<string, unknown>) =>
    request<UtilityAsset>('/api/v1/assets', { method: 'POST', body: JSON.stringify(payload) }),
  updateAsset: (assetId: number, payload: Record<string, unknown>) =>
    request<UtilityAsset>(`/api/v1/assets/${assetId}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteAsset: (assetId: number) =>
    request<{ message: string }>(`/api/v1/assets/${assetId}`, { method: 'DELETE' }),

  // Data Quality
  getQualityIssues: (params: {
    severity?: string
    issue_type?: string
    status_filter?: string
    search?: string
  }) => {
    const qs = new URLSearchParams()
    if (params.severity && params.severity !== 'all') qs.set('severity', params.severity)
    if (params.issue_type && params.issue_type !== 'all') qs.set('issue_type', params.issue_type)
    if (params.status_filter && params.status_filter !== 'all') qs.set('status_filter', params.status_filter)
    if (params.search?.trim()) qs.set('search', params.search.trim())
    return request<DataQualityIssue[]>(`/api/v1/quality/issues?${qs.toString()}`)
  },
  runQualityScan: () =>
    request<{
      assets_scanned: number
      issues_detected: number
      new_issues_created: number
      existing_open_issues: number
    }>('/api/v1/quality/scan', { method: 'POST' }),
  updateQualityIssue: (id: number, payload: { resolution_status?: string; resolution_notes?: string; assigned_to_id?: number }) =>
    request<DataQualityIssue>(`/api/v1/quality/issues/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  // Uncertainty
  getUncertaintySummary: () =>
    request<{
      total_assets: number
      statuses: {
        status: string
        count: number
        percentage: number
        avg_confidence: number
        explanation: string
      }[]
      utility_uncertainty_matrix: Record<string, string | number>[]
      conflicting_records: {
        id: number
        asset_uid: string
        name: string
        utility_type: string
        ward_zone?: string
        confidence_score?: number
        confidence_notes?: string
        evidence_count: number
        evidence_summaries: {
          evidence_type: string
          status_assigned: string
          reported_depth_m?: number
          summary: string
        }[]
      }[]
      guidance: string
    }>('/api/v1/uncertainty/summary'),

  // Excavation
  getAssessments: () => request<ExcavationAssessment[]>('/api/v1/excavation/assessments'),
  createAssessment: (payload: {
    name: string
    description?: string
    polygon_geojson: GeoJSON.Geometry
    buffer_distance_m: number
  }) =>
    request<ExcavationAssessment>('/api/v1/excavation/assessments', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  // Priorities
  getScoringConfig: () => request<ScoringConfig>('/api/v1/priorities/config'),
  updateScoringConfig: (payload: { weights: Record<string, number>; stale_threshold_years: number }) =>
    request<ScoringConfig>('/api/v1/priorities/config', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  getPriorityScores: (category?: string) => {
    const qs = category && category !== 'all' ? `?category=${encodeURIComponent(category)}` : ''
    return request<InspectionPriorityItem[]>(`/api/v1/priorities/scores${qs}`)
  },
  getInspectionTasks: (statusFilter?: string) => {
    const qs = statusFilter && statusFilter !== 'all' ? `?status_filter=${encodeURIComponent(statusFilter)}` : ''
    return request<InspectionTask[]>(`/api/v1/priorities/tasks${qs}`)
  },
  createInspectionTask: (payload: { title: string; asset_id?: number; assessment_id?: number }) =>
    request<InspectionTask>('/api/v1/priorities/tasks', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateInspectionTask: (id: number, payload: { status?: string; assigned_to_id?: number }) =>
    request<InspectionTask>(`/api/v1/priorities/tasks/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  // Data Sources & Imports
  getDataSources: () => request<DataSource[]>('/api/v1/sources'),
  createDataSource: (payload: Record<string, unknown>) =>
    request<DataSource>('/api/v1/sources', { method: 'POST', body: JSON.stringify(payload) }),
  previewImport: (file: File, fileFormat: string) => {
    const fd = new FormData()
    fd.append('file', file)
    fd.append('file_format', fileFormat)
    return request<{
      filename: string
      file_format: string
      total_rows: number
      columns: string[]
      detected_crs: string | null
      sample_rows: Record<string, unknown>[]
      crs_warning: string | null
    }>('/api/v1/imports/preview', { method: 'POST', body: fd })
  },
  executeImport: (
    file: File,
    fileFormat: string,
    declaredCrs: string,
    fieldMapping: Record<string, string>,
    defaultSourceId?: number | null,
    dryRun = false
  ) => {
    const fd = new FormData()
    fd.append('file', file)
    fd.append('file_format', fileFormat)
    fd.append('declared_crs', declaredCrs)
    fd.append('field_mapping_json', JSON.stringify(fieldMapping))
    if (defaultSourceId) fd.append('default_source_id', String(defaultSourceId))
    fd.append('dry_run', String(dryRun))
    return request<{
      job_uid: string
      dry_run: boolean
      filename: string
      declared_crs: string
      total_rows: number
      imported_rows: number
      rejected_rows: number
      errors: { row: number; asset_uid: string; errors: string[] }[]
    }>('/api/v1/imports/execute', { method: 'POST', body: fd })
  },
  getImportHistory: () =>
    request<
      {
        id: number
        job_uid: string
        filename: string
        file_format: string
        declared_crs: string
        total_rows: number
        imported_rows: number
        rejected_rows: number
        created_at: string
      }[]
    >('/api/v1/imports/history'),

  // Reports
  getReports: () => request<ReportRecord[]>('/api/v1/reports'),
  generateReport: (payload: {
    report_type: string
    format: 'pdf' | 'csv'
    title?: string
    assessment_id?: number
  }) =>
    downloadBlob('/api/v1/reports/generate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  redownloadReport: (id: number) => downloadBlob(`/api/v1/reports/${id}/download`),

  // Notifications
  getNotifications: () => request<NotificationItem[]>('/api/v1/notifications'),
  markNotificationRead: (id: number) =>
    request<NotificationItem>(`/api/v1/notifications/${id}/read`, { method: 'PATCH' }),
  markAllNotificationsRead: () =>
    request<{ message: string }>('/api/v1/notifications/mark-all-read', { method: 'POST' }),

  // Audit
  getAuditLogs: (action?: string, search?: string) => {
    const qs = new URLSearchParams()
    if (action && action !== 'all') qs.set('action', action)
    if (search?.trim()) qs.set('search', search.trim())
    return request<AuditEvent[]>(`/api/v1/audit?${qs.toString()}`)
  },

  // Admin
  getAdminUsers: () => request<User[]>('/api/v1/admin/users'),
  createAdminUser: (payload: {
    email: string
    full_name: string
    password: string
    role_name: string
    organization: string
  }) => request<User>('/api/v1/admin/users', { method: 'POST', body: JSON.stringify(payload) }),
  updateAdminUser: (id: number, payload: { role_name: string; is_active?: boolean }) =>
    request<User>(`/api/v1/admin/users/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),

  // Assistant
  queryAssistant: (question: string) =>
    request<{
      answer: string
      mode: string
      data_highlights: Record<string, unknown>[]
      suggested_links: { label: string; path: string }[]
      safety_note: string
    }>('/api/v1/assistant/query', { method: 'POST', body: JSON.stringify({ question }) }),
}
