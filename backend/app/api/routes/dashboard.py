"""Database-driven Dashboard KPIs and chart summary endpoint."""

from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.config import settings
from app.database.session import get_db
from app.models.domain import (
    AuditEvent,
    DataQualityIssue,
    ExcavationAssessment,
    InspectionTask,
    User,
    UtilityAsset,
    UtilityType,
)
from app.schemas.domain import DashboardSummaryResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("dashboard:read")),
) -> DashboardSummaryResponse:
    assets = db.query(UtilityAsset).all()
    utility_types = {ut.id: ut for ut in db.query(UtilityType).all()}
    issues = db.query(DataQualityIssue).all()
    tasks = db.query(InspectionTask).all()
    assessments = (
        db.query(ExcavationAssessment)
        .order_by(ExcavationAssessment.created_at.desc())
        .limit(5)
        .all()
    )
    recent_audit = (
        db.query(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(10).all()
    )

    # Calculate total network length via PostGIS in metric projection
    total_length_m = db.execute(
        text(
            """
            SELECT COALESCE(
                SUM(
                    CASE
                        WHEN ST_GeometryType(geometry) IN ('ST_LineString', 'ST_MultiLineString')
                        THEN ST_Length(ST_Transform(geometry, :metric_srid))
                        ELSE 0
                    END
                ), 0
            )::float
            FROM utility_assets
            WHERE geometry IS NOT NULL AND ST_IsValid(geometry);
            """
        ),
        {"metric_srid": settings.METRIC_SRID},
    ).scalar() or 0.0

    # Utility distribution
    type_counts: Counter[int] = Counter(a.utility_type_id for a in assets)
    utility_distribution = [
        {
            "code": ut.code,
            "name": ut.name,
            "color": ut.color,
            "count": type_counts.get(ut.id, 0),
        }
        for ut in utility_types.values()
    ]

    # Verification status breakdown
    ver_counts: Counter[str] = Counter(a.verification_status for a in assets)
    status_colors = {
        "Verified": "#10b981",
        "Approximate": "#3b82f6",
        "Unverified": "#f59e0b",
        "Conflicting": "#ef4444",
        "Unknown": "#64748b",
    }
    verification_breakdown = [
        {"status": s, "count": ver_counts.get(s, 0), "color": status_colors[s]}
        for s in ["Verified", "Approximate", "Unverified", "Conflicting", "Unknown"]
    ]

    # Quality issues charts
    open_issues = [i for i in issues if i.resolution_status in {"Open", "In Review"}]
    q_type_counts = Counter(i.issue_type for i in open_issues)
    quality_by_type = [
        {"issue_type": k.replace("_", " ").title(), "raw_type": k, "count": v}
        for k, v in q_type_counts.most_common()
    ]
    sev_counts = Counter(i.severity for i in open_issues)
    sev_colors = {"Critical": "#ef4444", "High": "#f97316", "Medium": "#f59e0b", "Low": "#38bdf8"}
    quality_by_severity = [
        {"severity": s, "count": sev_counts.get(s, 0), "color": sev_colors[s]}
        for s in ["Critical", "High", "Medium", "Low"]
    ]

    # Inspection priority summary
    prio_counts = Counter(t.priority_category for t in tasks if t.status != "Completed")
    priority_summary = [
        {"category": c, "count": prio_counts.get(c, 0)}
        for c in ["Critical", "High", "Medium", "Low"]
    ]

    high_prio = sum(
        1
        for t in tasks
        if t.priority_category in {"Critical", "High"} and t.status != "Completed"
    )
    total_assessments = db.query(ExcavationAssessment).count()

    return DashboardSummaryResponse(
        total_assets=len(assets),
        total_network_length_km=round(float(total_length_m) / 1000.0, 2),
        open_quality_issues=len(open_issues),
        total_quality_issues=len(issues),
        verified_assets=ver_counts.get("Verified", 0),
        approximate_assets=ver_counts.get("Approximate", 0),
        unverified_assets=ver_counts.get("Unverified", 0),
        conflicting_assets=ver_counts.get("Conflicting", 0),
        unknown_assets=ver_counts.get("Unknown", 0),
        high_priority_inspections=high_prio,
        recent_assessments_count=total_assessments,
        synthetic_data_notice=(
            "Demonstration workspace uses fictional synthetic data for Navapur Central Sector. "
            "Locations do not represent real underground utilities."
        ),
        utility_distribution=utility_distribution,
        quality_by_type=quality_by_type,
        quality_by_severity=quality_by_severity,
        verification_breakdown=verification_breakdown,
        priority_summary=priority_summary,
        recent_assessments=[
            {
                "id": a.id,
                "assessment_uid": a.assessment_uid,
                "name": a.name,
                "area_sqm": a.area_sqm,
                "intersecting_count": a.intersecting_count,
                "nearby_count": a.nearby_count,
                "conflicting_count": a.conflicting_count,
                "highest_priority_score": a.highest_priority_score,
                "created_at": a.created_at.isoformat(),
            }
            for a in assessments
        ],
        recent_activity=[
            {
                "id": ev.id,
                "action": ev.action,
                "entity_type": ev.entity_type,
                "entity_id": ev.entity_id,
                "user_email": ev.user_email,
                "created_at": ev.created_at.isoformat(),
                "details": ev.details,
            }
            for ev in recent_audit
        ],
    )
