export interface User {
  id: number
  email: string
  full_name: string
  organization: string
  is_active: boolean
  role_name: 'ADMIN' | 'USER'
  permissions: string[]
  last_login_at?: string | null
  created_at: string
}

export interface UndergroundAsset3D {
  id: number
  asset_uid: string
  name: string
  utility_type: string
  utility_name: string
  color: string
  verification_status: string
  confidence_score?: number | null
  recorded_depth_m: number | null
  depth_known: boolean
  diameter_mm: number | null
  material?: string | null
  condition?: string | null
  installation_year?: number | null
  ward_zone?: string | null
  source_name?: string | null
  source_reference?: string | null
  is_synthetic: boolean
  local_coords: [number, number][]
}

export interface Underground3DResponse {
  metric_srid: number
  bounds: {
    min_x: number
    max_x: number
    min_y: number
    max_y: number
    width_m: number
    height_m: number
  }
  max_recorded_depth_m: number
  total_assets: number
  unknown_depth_count: number
  assets: UndergroundAsset3D[]
  disclaimer: string
}

export interface CrossSectionUtility {
  asset_id: number
  asset_uid: string
  name: string
  utility_type: string
  utility_name: string
  color: string
  verification_status: string
  recorded_depth_m: number | null
  depth_classification: 'measured' | 'approximate' | 'unknown'
  diameter_mm: number | null
  material?: string | null
  condition?: string | null
  source_name?: string | null
  is_intersecting: boolean
  offset_m: number
  chainage_m: number
}

export interface CrossSectionResponse {
  transect_length_m: number
  buffer_m: number
  count: number
  utilities: CrossSectionUtility[]
  safety_warning: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
  expires_in_minutes: number
  user: User
}

export interface DatabaseHealth {
  status: string
  database_connected: boolean
  postgis_available: boolean
  postgis_version?: string | null
  postgres_version?: string | null
  connection_mode: string
  tls_required: boolean
  message: string
}

export interface UtilityType {
  id: number
  code: string
  name: string
  color: string
  criticality_weight: number
  description: string
}

export interface UtilityAsset {
  id: number
  asset_uid: string
  name: string
  utility_type_code: string
  utility_type_name: string
  utility_color: string
  geometry_geojson?: GeoJSON.Geometry | null
  geometry_type?: string | null
  length_m?: number | null
  source_srid?: number | null
  installation_year?: number | null
  material?: string | null
  diameter_mm?: number | null
  recorded_depth_m?: number | null
  condition: string
  source_id?: number | null
  source_name?: string | null
  source_reference?: string | null
  verification_status: 'Verified' | 'Approximate' | 'Conflicting' | 'Unverified' | 'Unknown'
  confidence_score?: number | null
  confidence_notes?: string | null
  ward_zone?: string | null
  is_synthetic: boolean
  notes?: string | null
  open_issue_count: number
  last_verified_at?: string | null
  created_at: string
  updated_at: string
}

export interface PaginatedAssets {
  items: UtilityAsset[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface AssetEvidence {
  id: number
  asset_id: number
  source_id?: number | null
  source_name?: string | null
  evidence_type: string
  status_assigned: string
  reported_depth_m?: number | null
  reported_material?: string | null
  summary: string
  observed_date?: string | null
  created_at: string
}

export interface DataQualityIssue {
  id: number
  issue_uid: string
  asset_id?: number | null
  asset_uid_ref: string
  asset_name?: string | null
  utility_type?: string | null
  issue_type: string
  severity: 'Critical' | 'High' | 'Medium' | 'Low'
  explanation: string
  recommended_action: string
  resolution_status: 'Open' | 'In Review' | 'Resolved' | 'Ignored'
  assigned_to_id?: number | null
  assigned_to_email?: string | null
  resolved_by_email?: string | null
  resolution_notes?: string | null
  detected_at: string
  resolved_at?: string | null
}

export interface AssessmentConflict {
  id: number
  asset_id?: number | null
  asset_uid_ref: string
  asset_name: string
  relationship_type: string
  distance_m: number
  utility_type: string
  verification_status: string
  priority_score: number
  priority_category: string
  explanation: string
}

export interface ExcavationAssessment {
  id: number
  assessment_uid: string
  name: string
  description?: string | null
  polygon_geojson: GeoJSON.Geometry
  buffer_distance_m: number
  area_sqm: number
  intersecting_count: number
  nearby_count: number
  uncertain_count: number
  conflicting_count: number
  highest_priority_score: number
  summary: string
  safety_warning: string
  is_synthetic: boolean
  created_at: string
  conflicts: AssessmentConflict[]
}

export interface ScoringConfig {
  id: number
  name: string
  weights: Record<string, number>
  stale_threshold_years: number
  is_active: boolean
  updated_at: string
}

export interface PriorityFactor {
  factor: string
  score: number
  max_weight: number
  reason: string
}

export interface InspectionPriorityItem {
  asset_id: number
  asset_uid: string
  asset_name: string
  utility_type: string
  verification_status: string
  ward_zone?: string | null
  priority_score: number
  priority_category: string
  contributing_factors: PriorityFactor[]
  recommended_actions: string[]
  methodology_note: string
}

export interface InspectionTask {
  id: number
  task_uid: string
  title: string
  asset_id?: number | null
  asset_uid_ref?: string | null
  assessment_id?: number | null
  priority_score: number
  priority_category: string
  contributing_factors: PriorityFactor[]
  recommended_actions: string[]
  status: 'Pending' | 'Assigned' | 'In Progress' | 'Completed'
  assigned_to_id?: number | null
  assigned_to_email?: string | null
  due_date?: string | null
  methodology_note: string
  is_synthetic: boolean
  created_at: string
  updated_at: string
}

export interface DataSource {
  id: number
  code: string
  name: string
  source_type: string
  provider: string
  reliability_rating: string
  crs_code?: string | null
  survey_date?: string | null
  ingestion_date: string
  coverage_area: string
  notes?: string | null
  is_synthetic: boolean
  asset_count: number
  open_issue_count: number
  created_at: string
}

export interface ReportRecord {
  id: number
  report_uid: string
  report_type: string
  title: string
  format: string
  parameters: Record<string, unknown>
  summary: string
  data_sources_used: string[]
  methodology: string
  limitations: string
  file_name: string
  created_by_email?: string | null
  created_at: string
}

export interface NotificationItem {
  id: number
  title: string
  message: string
  category: string
  severity: string
  is_read: boolean
  link_path?: string | null
  created_at: string
}

export interface AuditEvent {
  id: number
  user_email: string
  action: string
  entity_type: string
  entity_id: string
  details: Record<string, unknown>
  ip_address?: string | null
  created_at: string
}

export interface DashboardSummary {
  total_assets: number
  total_network_length_km: number
  open_quality_issues: number
  total_quality_issues: number
  verified_assets: number
  approximate_assets: number
  unverified_assets: number
  conflicting_assets: number
  unknown_assets: number
  high_priority_inspections: number
  recent_assessments_count: number
  synthetic_data_notice: string
  utility_distribution: { code: string; name: string; color: string; count: number }[]
  quality_by_type: { issue_type: string; raw_type: string; count: number }[]
  quality_by_severity: { severity: string; count: number; color: string }[]
  verification_breakdown: { status: string; count: number; color: string }[]
  priority_summary: { category: string; count: number }[]
  recent_assessments: {
    id: number
    assessment_uid: string
    name: string
    area_sqm: number
    intersecting_count: number
    nearby_count: number
    conflicting_count: number
    highest_priority_score: number
    created_at: string
  }[]
  recent_activity: {
    id: number
    action: string
    entity_type: string
    entity_id: string
    user_email: string
    created_at: string
    details: Record<string, unknown>
  }[]
}
