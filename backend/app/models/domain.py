"""Relational and PostGIS domain models for InvisibleCity."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    permissions: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    users: Mapped[list[User]] = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    organization: Mapped[str] = mapped_column(
        String(150), nullable=False, default="InvisibleCity Municipal Cell"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    role: Mapped[Role] = relationship("Role", back_populates="users")


class UtilityType(Base):
    __tablename__ = "utility_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    color: Mapped[str] = mapped_column(String(20), nullable=False)
    criticality_weight: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")

    assets: Mapped[list[UtilityAsset]] = relationship(
        "UtilityAsset", back_populates="utility_type"
    )


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    source_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(160), nullable=False)
    reliability_rating: Mapped[str] = mapped_column(
        String(30), nullable=False, default="Medium"
    )
    crs_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    survey_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ingestion_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    coverage_area: Mapped[str] = mapped_column(String(160), nullable=False, default="Central Sector")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    assets: Mapped[list[UtilityAsset]] = relationship("UtilityAsset", back_populates="source")


class UtilityAsset(Base):
    __tablename__ = "utility_assets"

    __table_args__ = (
        CheckConstraint(
            "verification_status IN ('Verified','Approximate','Conflicting','Unverified','Unknown')",
            name="ck_utility_assets_verification_status",
        ),
        CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 100)",
            name="ck_utility_assets_confidence_range",
        ),
        Index("ix_utility_assets_geom_gist", "geometry", postgresql_using="gist"),
        Index("ix_utility_assets_type_status", "utility_type_id", "verification_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    asset_uid: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    utility_type_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("utility_types.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    geometry: Mapped[Any | None] = mapped_column(
        Geometry(geometry_type="GEOMETRY", srid=4326, spatial_index=False), nullable=True
    )
    source_srid: Mapped[int | None] = mapped_column(Integer, nullable=True)
    installation_year: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    material: Mapped[str | None] = mapped_column(String(100), nullable=True)
    diameter_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    recorded_depth_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    condition: Mapped[str] = mapped_column(String(40), nullable=False, default="Unknown")
    source_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True, index=True
    )
    source_reference: Mapped[str | None] = mapped_column(String(200), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="Unverified", index=True
    )
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    ward_zone: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow, index=True
    )

    utility_type: Mapped[UtilityType] = relationship("UtilityType", back_populates="assets")
    source: Mapped[DataSource | None] = relationship("DataSource", back_populates="assets")
    evidence_records: Mapped[list[AssetEvidence]] = relationship(
        "AssetEvidence", back_populates="asset", cascade="all, delete-orphan"
    )
    quality_issues: Mapped[list[DataQualityIssue]] = relationship(
        "DataQualityIssue", back_populates="asset"
    )


class AssetEvidence(Base):
    __tablename__ = "asset_evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    asset_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("utility_assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True
    )
    evidence_type: Mapped[str] = mapped_column(String(60), nullable=False)
    status_assigned: Mapped[str] = mapped_column(String(30), nullable=False)
    reported_depth_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    reported_material: Mapped[str | None] = mapped_column(String(100), nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    observed_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    asset: Mapped[UtilityAsset] = relationship("UtilityAsset", back_populates="evidence_records")
    source: Mapped[DataSource | None] = relationship("DataSource")


class DataQualityIssue(Base):
    __tablename__ = "data_quality_issues"

    __table_args__ = (
        CheckConstraint(
            "severity IN ('Critical','High','Medium','Low')",
            name="ck_quality_issues_severity",
        ),
        CheckConstraint(
            "resolution_status IN ('Open','In Review','Resolved','Ignored')",
            name="ck_quality_issues_status",
        ),
        Index("ix_quality_issues_type_status", "issue_type", "resolution_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_uid: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    asset_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("utility_assets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    asset_uid_ref: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    issue_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    resolution_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="Open", index=True
    )
    assigned_to_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    resolved_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    asset: Mapped[UtilityAsset | None] = relationship(
        "UtilityAsset", back_populates="quality_issues"
    )
    assigned_to: Mapped[User | None] = relationship("User", foreign_keys=[assigned_to_id])
    resolved_by: Mapped[User | None] = relationship("User", foreign_keys=[resolved_by_id])


class ExcavationAssessment(Base):
    __tablename__ = "excavation_assessments"

    __table_args__ = (
        Index("ix_excavation_assessments_geom_gist", "polygon_geom", postgresql_using="gist"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_uid: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    polygon_geom: Mapped[Any] = mapped_column(
        Geometry(geometry_type="POLYGON", srid=4326, spatial_index=False), nullable=False
    )
    buffer_distance_m: Mapped[float] = mapped_column(Float, nullable=False, default=15.0)
    area_sqm: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    intersecting_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    nearby_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    uncertain_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    conflicting_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    highest_priority_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    safety_warning: Mapped[str] = mapped_column(Text, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )

    conflicts: Mapped[list[AssessmentConflict]] = relationship(
        "AssessmentConflict", back_populates="assessment", cascade="all, delete-orphan"
    )
    created_by: Mapped[User | None] = relationship("User")


class AssessmentConflict(Base):
    __tablename__ = "assessment_conflicts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("excavation_assessments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    asset_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("utility_assets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    asset_uid_ref: Mapped[str] = mapped_column(String(80), nullable=False)
    asset_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    relationship_type: Mapped[str] = mapped_column(String(40), nullable=False)
    distance_m: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    utility_type: Mapped[str] = mapped_column(String(50), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(30), nullable=False)
    priority_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    priority_category: Mapped[str] = mapped_column(String(20), nullable=False, default="Low")
    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")

    assessment: Mapped[ExcavationAssessment] = relationship(
        "ExcavationAssessment", back_populates="conflicts"
    )


class InspectionTask(Base):
    __tablename__ = "inspection_tasks"

    __table_args__ = (
        CheckConstraint(
            "priority_category IN ('Critical','High','Medium','Low')",
            name="ck_inspection_tasks_priority_category",
        ),
        CheckConstraint(
            "status IN ('Pending','Assigned','In Progress','Completed')",
            name="ck_inspection_tasks_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_uid: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    asset_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("utility_assets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    assessment_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("excavation_assessments.id", ondelete="SET NULL"), nullable=True
    )
    priority_score: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    priority_category: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    contributing_factors: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    recommended_actions: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="Pending", index=True)
    assigned_to_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    methodology_note: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=(
            "Heuristic inspection priority score derived from record uncertainty, "
            "data quality issues, age, conflicts, missing depth, utility criticality, "
            "and proximity. Not a validated physical risk prediction."
        ),
    )
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    asset: Mapped[UtilityAsset | None] = relationship("UtilityAsset")
    assigned_to: Mapped[User | None] = relationship("User")


class ScoringConfig(Base):
    __tablename__ = "scoring_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    weights: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False)
    stale_threshold_years: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_uid: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    report_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    format: Mapped[str] = mapped_column(String(16), nullable=False)
    parameters: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    data_sources_used: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    methodology: Mapped[str] = mapped_column(Text, nullable=False, default="")
    limitations: Mapped[str] = mapped_column(Text, nullable=False, default="")
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )

    created_by: Mapped[User | None] = relationship("User")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False, default="system")
    severity: Mapped[str] = mapped_column(String(20), nullable=False, default="info")
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    link_path: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    user_email: Mapped[str] = mapped_column(String(255), nullable=False, default="system")
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    entity_id: Mapped[str] = mapped_column(String(120), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )


class ImportJob(Base):
    __tablename__ = "import_jobs"

    __table_args__ = (UniqueConstraint("job_uid", name="uq_import_jobs_uid"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_uid: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_format: Mapped[str] = mapped_column(String(40), nullable=False)
    declared_crs: Mapped[str] = mapped_column(String(60), nullable=False)
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    imported_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rejected_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_summary: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    created_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )
