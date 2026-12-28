"""Pydantic v2 request and response schemas for InvisibleCity."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

VerificationStatus = Literal["Verified", "Approximate", "Conflicting", "Unverified", "Unknown"]
SeverityLevel = Literal["Critical", "High", "Medium", "Low"]
IssueResolutionStatus = Literal["Open", "In Review", "Resolved", "Ignored"]
InspectionStatus = Literal["Pending", "Assigned", "In Progress", "Completed"]
ReportType = Literal[
    "excavation_screening", "data_quality", "utility_inventory", "inspection_priority"
]
ReportFormat = Literal["pdf", "csv"]


class MessageResponse(BaseModel):
    message: str


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    environment: str
    timestamp: datetime


class DatabaseHealthResponse(BaseModel):
    status: str
    database_connected: bool
    postgis_available: bool
    postgis_version: str | None = None
    postgres_version: str | None = None
    connection_mode: str
    tls_required: bool
    message: str


# --- Auth & Users ---
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    organization: str = Field(default="Municipal Engineering Cell", max_length=150)


class RoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str
    permissions: list[str]


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    organization: str
    is_active: bool
    role_name: str
    permissions: list[str]
    last_login_at: datetime | None = None
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserOut


class UserRoleUpdate(BaseModel):
    role_name: Literal["Administrator", "Engineer", "Data Analyst", "Viewer"]
    is_active: bool | None = None


class AdminCreateUser(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    role_name: Literal["Administrator", "Engineer", "Data Analyst", "Viewer"]
    organization: str = "Municipal Engineering Cell"


# --- Utility Types & Sources ---
class UtilityTypeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    color: str
    criticality_weight: float
    description: str


class DataSourceCreate(BaseModel):
    code: str = Field(min_length=2, max_length=60)
    name: str = Field(min_length=2, max_length=180)
    source_type: str = Field(min_length=2, max_length=80)
    provider: str = Field(min_length=2, max_length=160)
    reliability_rating: Literal["High", "Medium", "Low", "Legacy"] = "Medium"
    crs_code: str | None = "EPSG:4326"
    survey_date: datetime | None = None
    coverage_area: str = "Central Sector"
    notes: str | None = None


class DataSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    source_type: str
    provider: str
    reliability_rating: str
    crs_code: str | None = None
    survey_date: datetime | None = None
    ingestion_date: datetime
    coverage_area: str
    notes: str | None = None
    is_synthetic: bool
    asset_count: int = 0
    open_issue_count: int = 0
    created_at: datetime


# --- Evidence & Utility Assets ---
class AssetEvidenceCreate(BaseModel):
    source_id: int | None = None
    evidence_type: str = Field(min_length=2, max_length=60)
    status_assigned: VerificationStatus
    reported_depth_m: float | None = Field(default=None, ge=0, le=50)
    reported_material: str | None = None
    summary: str = Field(min_length=3)
    observed_date: datetime | None = None


class AssetEvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    asset_id: int
    source_id: int | None = None
    source_name: str | None = None
    evidence_type: str
    status_assigned: str
    reported_depth_m: float | None = None
    reported_material: str | None = None
    summary: str
    observed_date: datetime | None = None
    created_at: datetime


class UtilityAssetCreate(BaseModel):
    asset_uid: str = Field(min_length=2, max_length=80)
    name: str = Field(min_length=2, max_length=200)
    utility_type_code: str
    geometry_geojson: dict[str, Any] | None = None
    source_srid: int | None = 4326
    installation_year: int | None = Field(default=None, ge=1900, le=2030)
    material: str | None = Field(default=None, max_length=100)
    diameter_mm: float | None = Field(default=None, ge=0, le=10000)
    recorded_depth_m: float | None = Field(default=None, ge=0, le=50)
    condition: str = "Unknown"
    source_id: int | None = None
    source_reference: str | None = Field(default=None, max_length=200)
    verification_status: VerificationStatus = "Unverified"
    confidence_score: float | None = Field(default=None, ge=0, le=100)
    confidence_notes: str | None = None
    ward_zone: str | None = None
    notes: str | None = None


class UtilityAssetUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    utility_type_code: str | None = None
    geometry_geojson: dict[str, Any] | None = None
    source_srid: int | None = None
    installation_year: int | None = Field(default=None, ge=1900, le=2030)
    material: str | None = None
    diameter_mm: float | None = Field(default=None, ge=0, le=10000)
    recorded_depth_m: float | None = Field(default=None, ge=0, le=50)
    condition: str | None = None
    source_id: int | None = None
    source_reference: str | None = None
    verification_status: VerificationStatus | None = None
    confidence_score: float | None = Field(default=None, ge=0, le=100)
    confidence_notes: str | None = None
    ward_zone: str | None = None
    notes: str | None = None


class UtilityAssetOut(BaseModel):
    id: int
    asset_uid: str
    name: str
    utility_type_code: str
    utility_type_name: str
    utility_color: str
    geometry_geojson: dict[str, Any] | None = None
    geometry_type: str | None = None
    length_m: float | None = None
    source_srid: int | None = None
    installation_year: int | None = None
    material: str | None = None
    diameter_mm: float | None = None
    recorded_depth_m: float | None = None
    condition: str
    source_id: int | None = None
    source_name: str | None = None
    source_reference: str | None = None
    verification_status: str
    confidence_score: float | None = None
    confidence_notes: str | None = None
    ward_zone: str | None = None
    is_synthetic: bool
    notes: str | None = None
    open_issue_count: int = 0
    last_verified_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class PaginatedAssetsResponse(BaseModel):
    items: list[UtilityAssetOut]
    total: int
    page: int
    page_size: int
    total_pages: int


# --- Data Quality ---
class DataQualityIssueOut(BaseModel):
    id: int
    issue_uid: str
    asset_id: int | None = None
    asset_uid_ref: str
    asset_name: str | None = None
    utility_type: str | None = None
    issue_type: str
    severity: str
    explanation: str
    recommended_action: str
    resolution_status: str
    assigned_to_id: int | None = None
    assigned_to_email: str | None = None
    resolved_by_email: str | None = None
    resolution_notes: str | None = None
    detected_at: datetime
    resolved_at: datetime | None = None


class DataQualityIssueUpdate(BaseModel):
    resolution_status: IssueResolutionStatus | None = None
    assigned_to_id: int | None = None
    resolution_notes: str | None = None


class QualityScanResponse(BaseModel):
    assets_scanned: int
    issues_detected: int
    new_issues_created: int
    existing_open_issues: int
    by_type: dict[str, int]
    by_severity: dict[str, int]


# --- Excavation Planner ---
class ExcavationAssessmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str | None = None
    polygon_geojson: dict[str, Any]
    buffer_distance_m: float = Field(default=15.0, ge=1.0, le=500.0)


class AssessmentConflictOut(BaseModel):
    id: int
    asset_id: int | None = None
    asset_uid_ref: str
    asset_name: str
    relationship_type: str
    distance_m: float
    utility_type: str
    verification_status: str
    priority_score: float
    priority_category: str
    explanation: str


class ExcavationAssessmentOut(BaseModel):
    id: int
    assessment_uid: str
    name: str
    description: str | None = None
    polygon_geojson: dict[str, Any]
    buffer_distance_m: float
    area_sqm: float
    intersecting_count: int
    nearby_count: int
    uncertain_count: int
    conflicting_count: int
    highest_priority_score: float
    summary: str
    safety_warning: str
    is_synthetic: bool
    created_at: datetime
    conflicts: list[AssessmentConflictOut] = []


# --- Inspection Priorities ---
class ScoringConfigUpdate(BaseModel):
    weights: dict[str, float]
    stale_threshold_years: int = Field(default=5, ge=1, le=50)


class ScoringConfigOut(BaseModel):
    id: int
    name: str
    weights: dict[str, float]
    stale_threshold_years: int
    is_active: bool
    updated_at: datetime


class InspectionPriorityItem(BaseModel):
    asset_id: int
    asset_uid: str
    asset_name: str
    utility_type: str
    verification_status: str
    ward_zone: str | None = None
    priority_score: float
    priority_category: str
    contributing_factors: list[dict[str, Any]]
    recommended_actions: list[str]
    methodology_note: str


class InspectionTaskCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    asset_id: int | None = None
    assessment_id: int | None = None
    due_date: datetime | None = None


class InspectionTaskUpdate(BaseModel):
    status: InspectionStatus | None = None
    assigned_to_id: int | None = None
    due_date: datetime | None = None


class InspectionTaskOut(BaseModel):
    id: int
    task_uid: str
    title: str
    asset_id: int | None = None
    asset_uid_ref: str | None = None
    assessment_id: int | None = None
    priority_score: float
    priority_category: str
    contributing_factors: list[dict[str, Any]]
    recommended_actions: list[str]
    status: str
    assigned_to_id: int | None = None
    assigned_to_email: str | None = None
    due_date: datetime | None = None
    methodology_note: str
    is_synthetic: bool
    created_at: datetime
    updated_at: datetime


# --- Reports ---
class ReportGenerateRequest(BaseModel):
    report_type: ReportType
    format: ReportFormat = "pdf"
    title: str | None = None
    assessment_id: int | None = None


class ReportOut(BaseModel):
    id: int
    report_uid: str
    report_type: str
    title: str
    format: str
    parameters: dict[str, Any]
    summary: str
    data_sources_used: list[str]
    methodology: str
    limitations: str
    file_name: str
    created_by_email: str | None = None
    created_at: datetime


# --- Notifications & Audit ---
class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    message: str
    category: str
    severity: str
    is_read: bool
    link_path: str | None = None
    created_at: datetime


class AuditEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_email: str
    action: str
    entity_type: str
    entity_id: str
    details: dict[str, Any]
    ip_address: str | None = None
    created_at: datetime


# --- Assistant ---
class AssistantQueryRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class AssistantQueryResponse(BaseModel):
    answer: str
    mode: str
    data_highlights: list[dict[str, Any]] = []
    suggested_links: list[dict[str, str]] = []
    safety_note: str


# --- Dashboard ---
class DashboardSummaryResponse(BaseModel):
    total_assets: int
    total_network_length_km: float
    open_quality_issues: int
    total_quality_issues: int
    verified_assets: int
    approximate_assets: int
    unverified_assets: int
    conflicting_assets: int
    unknown_assets: int
    high_priority_inspections: int
    recent_assessments_count: int
    synthetic_data_notice: str
    utility_distribution: list[dict[str, Any]]
    quality_by_type: list[dict[str, Any]]
    quality_by_severity: list[dict[str, Any]]
    verification_breakdown: list[dict[str, Any]]
    priority_summary: list[dict[str, Any]]
    recent_assessments: list[dict[str, Any]]
    recent_activity: list[dict[str, Any]]
