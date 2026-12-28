"""Initial InvisibleCity schema with PostGIS extension and spatial indexes.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-28
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import geoalchemy2

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable PostGIS idempotently before creating spatial tables
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis;")

    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("permissions", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_roles_name", "roles", ["name"])

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("organization", sa.String(length=150), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_index("ix_users_role_id", "users", ["role_id"])

    op.create_table(
        "utility_types",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("color", sa.String(length=20), nullable=False),
        sa.Column("criticality_weight", sa.Float(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index("ix_utility_types_code", "utility_types", ["code"])

    op.create_table(
        "data_sources",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(length=60), nullable=False),
        sa.Column("name", sa.String(length=180), nullable=False),
        sa.Column("source_type", sa.String(length=80), nullable=False),
        sa.Column("provider", sa.String(length=160), nullable=False),
        sa.Column("reliability_rating", sa.String(length=30), nullable=False),
        sa.Column("crs_code", sa.String(length=40), nullable=True),
        sa.Column("survey_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ingestion_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("coverage_area", sa.String(length=160), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index("ix_data_sources_code", "data_sources", ["code"])
    op.create_index("ix_data_sources_source_type", "data_sources", ["source_type"])

    op.create_table(
        "utility_assets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("asset_uid", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("utility_type_id", sa.Integer(), nullable=False),
        sa.Column(
            "geometry",
            geoalchemy2.types.Geometry(
                geometry_type="GEOMETRY", srid=4326, spatial_index=False
            ),
            nullable=True,
        ),
        sa.Column("source_srid", sa.Integer(), nullable=True),
        sa.Column("installation_year", sa.Integer(), nullable=True),
        sa.Column("material", sa.String(length=100), nullable=True),
        sa.Column("diameter_mm", sa.Float(), nullable=True),
        sa.Column("recorded_depth_m", sa.Float(), nullable=True),
        sa.Column("condition", sa.String(length=40), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=True),
        sa.Column("source_reference", sa.String(length=200), nullable=True),
        sa.Column("verification_status", sa.String(length=30), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column("confidence_notes", sa.Text(), nullable=True),
        sa.Column("ward_zone", sa.String(length=100), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "verification_status IN ('Verified','Approximate','Conflicting','Unverified','Unknown')",
            name="ck_utility_assets_verification_status",
        ),
        sa.CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 100)",
            name="ck_utility_assets_confidence_range",
        ),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["source_id"], ["data_sources.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["utility_type_id"], ["utility_types.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("asset_uid"),
    )
    op.create_index("ix_utility_assets_asset_uid", "utility_assets", ["asset_uid"])
    op.create_index("ix_utility_assets_name", "utility_assets", ["name"])
    op.create_index("ix_utility_assets_utility_type_id", "utility_assets", ["utility_type_id"])
    op.create_index("ix_utility_assets_installation_year", "utility_assets", ["installation_year"])
    op.create_index("ix_utility_assets_source_id", "utility_assets", ["source_id"])
    op.create_index(
        "ix_utility_assets_verification_status", "utility_assets", ["verification_status"]
    )
    op.create_index("ix_utility_assets_ward_zone", "utility_assets", ["ward_zone"])
    op.create_index("ix_utility_assets_updated_at", "utility_assets", ["updated_at"])
    op.create_index(
        "ix_utility_assets_type_status",
        "utility_assets",
        ["utility_type_id", "verification_status"],
    )
    op.create_index(
        "ix_utility_assets_geom_gist",
        "utility_assets",
        ["geometry"],
        postgresql_using="gist",
    )

    op.create_table(
        "asset_evidence",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("asset_id", sa.Integer(), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=True),
        sa.Column("evidence_type", sa.String(length=60), nullable=False),
        sa.Column("status_assigned", sa.String(length=30), nullable=False),
        sa.Column("reported_depth_m", sa.Float(), nullable=True),
        sa.Column("reported_material", sa.String(length=100), nullable=True),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("observed_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["utility_assets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_id"], ["data_sources.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_asset_evidence_asset_id", "asset_evidence", ["asset_id"])

    op.create_table(
        "data_quality_issues",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("issue_uid", sa.String(length=80), nullable=False),
        sa.Column("asset_id", sa.Integer(), nullable=True),
        sa.Column("asset_uid_ref", sa.String(length=80), nullable=False),
        sa.Column("issue_type", sa.String(length=60), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("recommended_action", sa.Text(), nullable=False),
        sa.Column("resolution_status", sa.String(length=30), nullable=False),
        sa.Column("assigned_to_id", sa.Integer(), nullable=True),
        sa.Column("resolved_by_id", sa.Integer(), nullable=True),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "severity IN ('Critical','High','Medium','Low')",
            name="ck_quality_issues_severity",
        ),
        sa.CheckConstraint(
            "resolution_status IN ('Open','In Review','Resolved','Ignored')",
            name="ck_quality_issues_status",
        ),
        sa.ForeignKeyConstraint(["asset_id"], ["utility_assets.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["assigned_to_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["resolved_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("issue_uid"),
    )
    op.create_index("ix_data_quality_issues_issue_uid", "data_quality_issues", ["issue_uid"])
    op.create_index("ix_data_quality_issues_asset_id", "data_quality_issues", ["asset_id"])
    op.create_index("ix_data_quality_issues_asset_uid_ref", "data_quality_issues", ["asset_uid_ref"])
    op.create_index("ix_data_quality_issues_issue_type", "data_quality_issues", ["issue_type"])
    op.create_index("ix_data_quality_issues_severity", "data_quality_issues", ["severity"])
    op.create_index(
        "ix_data_quality_issues_resolution_status", "data_quality_issues", ["resolution_status"]
    )
    op.create_index(
        "ix_quality_issues_type_status",
        "data_quality_issues",
        ["issue_type", "resolution_status"],
    )

    op.create_table(
        "excavation_assessments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("assessment_uid", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "polygon_geom",
            geoalchemy2.types.Geometry(
                geometry_type="POLYGON", srid=4326, spatial_index=False
            ),
            nullable=False,
        ),
        sa.Column("buffer_distance_m", sa.Float(), nullable=False),
        sa.Column("area_sqm", sa.Float(), nullable=False),
        sa.Column("intersecting_count", sa.Integer(), nullable=False),
        sa.Column("nearby_count", sa.Integer(), nullable=False),
        sa.Column("uncertain_count", sa.Integer(), nullable=False),
        sa.Column("conflicting_count", sa.Integer(), nullable=False),
        sa.Column("highest_priority_score", sa.Float(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("safety_warning", sa.Text(), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("assessment_uid"),
    )
    op.create_index(
        "ix_excavation_assessments_assessment_uid", "excavation_assessments", ["assessment_uid"]
    )
    op.create_index(
        "ix_excavation_assessments_created_at", "excavation_assessments", ["created_at"]
    )
    op.create_index(
        "ix_excavation_assessments_geom_gist",
        "excavation_assessments",
        ["polygon_geom"],
        postgresql_using="gist",
    )

    op.create_table(
        "assessment_conflicts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("assessment_id", sa.Integer(), nullable=False),
        sa.Column("asset_id", sa.Integer(), nullable=True),
        sa.Column("asset_uid_ref", sa.String(length=80), nullable=False),
        sa.Column("asset_name", sa.String(length=200), nullable=False),
        sa.Column("relationship_type", sa.String(length=40), nullable=False),
        sa.Column("distance_m", sa.Float(), nullable=False),
        sa.Column("utility_type", sa.String(length=50), nullable=False),
        sa.Column("verification_status", sa.String(length=30), nullable=False),
        sa.Column("priority_score", sa.Float(), nullable=False),
        sa.Column("priority_category", sa.String(length=20), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["assessment_id"], ["excavation_assessments.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["asset_id"], ["utility_assets.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_assessment_conflicts_assessment_id", "assessment_conflicts", ["assessment_id"]
    )
    op.create_index("ix_assessment_conflicts_asset_id", "assessment_conflicts", ["asset_id"])

    op.create_table(
        "inspection_tasks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("task_uid", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("asset_id", sa.Integer(), nullable=True),
        sa.Column("assessment_id", sa.Integer(), nullable=True),
        sa.Column("priority_score", sa.Float(), nullable=False),
        sa.Column("priority_category", sa.String(length=20), nullable=False),
        sa.Column("contributing_factors", sa.JSON(), nullable=False),
        sa.Column("recommended_actions", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("assigned_to_id", sa.Integer(), nullable=True),
        sa.Column("due_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("methodology_note", sa.Text(), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "priority_category IN ('Critical','High','Medium','Low')",
            name="ck_inspection_tasks_priority_category",
        ),
        sa.CheckConstraint(
            "status IN ('Pending','Assigned','In Progress','Completed')",
            name="ck_inspection_tasks_status",
        ),
        sa.ForeignKeyConstraint(
            ["assessment_id"], ["excavation_assessments.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["asset_id"], ["utility_assets.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["assigned_to_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("task_uid"),
    )
    op.create_index("ix_inspection_tasks_task_uid", "inspection_tasks", ["task_uid"])
    op.create_index("ix_inspection_tasks_asset_id", "inspection_tasks", ["asset_id"])
    op.create_index("ix_inspection_tasks_priority_score", "inspection_tasks", ["priority_score"])
    op.create_index(
        "ix_inspection_tasks_priority_category", "inspection_tasks", ["priority_category"]
    )
    op.create_index("ix_inspection_tasks_status", "inspection_tasks", ["status"])

    op.create_table(
        "scoring_configs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("weights", sa.JSON(), nullable=False),
        sa.Column("stale_threshold_years", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("updated_by_id", sa.Integer(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["updated_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )

    op.create_table(
        "reports",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("report_uid", sa.String(length=80), nullable=False),
        sa.Column("report_type", sa.String(length=60), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("format", sa.String(length=16), nullable=False),
        sa.Column("parameters", sa.JSON(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("data_sources_used", sa.JSON(), nullable=False),
        sa.Column("methodology", sa.Text(), nullable=False),
        sa.Column("limitations", sa.Text(), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("report_uid"),
    )
    op.create_index("ix_reports_report_uid", "reports", ["report_uid"])
    op.create_index("ix_reports_report_type", "reports", ["report_type"])
    op.create_index("ix_reports_created_at", "reports", ["created_at"])

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column("link_path", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_index("ix_notifications_is_read", "notifications", ["is_read"])
    op.create_index("ix_notifications_created_at", "notifications", ["created_at"])

    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("user_email", sa.String(length=255), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("entity_type", sa.String(length=80), nullable=False),
        sa.Column("entity_id", sa.String(length=120), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_events_user_id", "audit_events", ["user_id"])
    op.create_index("ix_audit_events_action", "audit_events", ["action"])
    op.create_index("ix_audit_events_entity_type", "audit_events", ["entity_type"])
    op.create_index("ix_audit_events_created_at", "audit_events", ["created_at"])

    op.create_table(
        "import_jobs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("job_uid", sa.String(length=80), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("file_format", sa.String(length=40), nullable=False),
        sa.Column("declared_crs", sa.String(length=60), nullable=False),
        sa.Column("total_rows", sa.Integer(), nullable=False),
        sa.Column("imported_rows", sa.Integer(), nullable=False),
        sa.Column("rejected_rows", sa.Integer(), nullable=False),
        sa.Column("error_summary", sa.JSON(), nullable=False),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_uid", name="uq_import_jobs_uid"),
    )
    op.create_index("ix_import_jobs_job_uid", "import_jobs", ["job_uid"])
    op.create_index("ix_import_jobs_created_at", "import_jobs", ["created_at"])


def downgrade() -> None:
    op.drop_table("import_jobs")
    op.drop_table("audit_events")
    op.drop_table("notifications")
    op.drop_table("reports")
    op.drop_table("scoring_configs")
    op.drop_table("inspection_tasks")
    op.drop_table("assessment_conflicts")
    op.drop_table("excavation_assessments")
    op.drop_table("data_quality_issues")
    op.drop_table("asset_evidence")
    op.drop_table("utility_assets")
    op.drop_table("data_sources")
    op.drop_table("utility_types")
    op.drop_table("users")
    op.drop_table("roles")
