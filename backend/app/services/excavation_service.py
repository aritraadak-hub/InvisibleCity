"""PostGIS-backed excavation screening service.

Uses ST_Intersects, ST_DWithin, ST_Distance, and ST_Area in metric CRS (EPSG:32643)
to screen underground utility records inside and near a proposed excavation polygon.

SAFETY: This is a record-based screening tool, NEVER an excavation clearance system.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from geoalchemy2.shape import from_shape
from shapely.geometry import Polygon
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import SpatialValidationError
from app.models.domain import (
    AssessmentConflict,
    DataQualityIssue,
    ExcavationAssessment,
    Notification,
    ScoringConfig,
    User,
    UtilityAsset,
)
from app.services.geo_utils import (
    check_wgs84_bounds,
    compute_metric_area_sqm,
    parse_geojson_geometry,
    validate_geometry,
)
from app.services.priority_engine import calculate_priority_score


def run_excavation_assessment(
    db: Session,
    *,
    name: str,
    polygon_geojson: dict[str, Any],
    buffer_distance_m: float = 15.0,
    description: str | None = None,
    user: User | None = None,
    is_synthetic: bool = False,
) -> ExcavationAssessment:
    """Validate polygon, execute PostGIS spatial screening, persist & return assessment."""
    raw_geom = parse_geojson_geometry(polygon_geojson)
    poly = validate_geometry(raw_geom, require_polygon=True)
    assert isinstance(poly, Polygon)

    if not check_wgs84_bounds(poly):
        raise SpatialValidationError(
            "Excavation polygon coordinates must be valid WGS84 longitude/latitude (EPSG:4326)."
        )

    area_sqm = compute_metric_area_sqm(poly, settings.METRIC_SRID)
    if area_sqm <= 0.1:
        raise SpatialValidationError("Excavation polygon area is too small (must exceed 0.1 m²).")

    polygon_wkt = poly.wkt
    metric_srid = settings.METRIC_SRID

    # Execute PostGIS ST_Intersects, ST_DWithin, ST_Distance in metric projection
    sql = text(
        """
        WITH target AS (
            SELECT
                ST_SetSRID(ST_GeomFromText(:poly_wkt), 4326) AS geom_4326,
                ST_Transform(ST_SetSRID(ST_GeomFromText(:poly_wkt), 4326), :metric_srid) AS geom_m
        )
        SELECT
            ua.id AS asset_id,
            ua.asset_uid,
            ua.name,
            ut.code AS utility_type_code,
            ua.verification_status,
            ua.installation_year,
            ua.recorded_depth_m,
            ST_Intersects(ua.geometry, target.geom_4326) AS is_intersecting,
            ROUND(
                ST_Distance(
                    ST_Transform(ua.geometry, :metric_srid),
                    target.geom_m
                )::numeric,
                2
            )::float AS distance_m
        FROM utility_assets ua
        JOIN utility_types ut ON ut.id = ua.utility_type_id
        CROSS JOIN target
        WHERE ua.geometry IS NOT NULL
          AND ST_IsValid(ua.geometry)
          AND (
              ST_Intersects(ua.geometry, target.geom_4326)
              OR ST_DWithin(
                  ST_Transform(ua.geometry, :metric_srid),
                  target.geom_m,
                  :buffer_m
              )
          )
        ORDER BY is_intersecting DESC, distance_m ASC;
        """
    )

    rows = db.execute(
        sql,
        {
            "poly_wkt": polygon_wkt,
            "metric_srid": metric_srid,
            "buffer_m": float(buffer_distance_m),
        },
    ).mappings().all()

    scoring_cfg = db.query(ScoringConfig).filter(ScoringConfig.is_active.is_(True)).first()
    weights = scoring_cfg.weights if scoring_cfg else None

    # Fetch open issue counts & evidence conflicts for matched assets
    asset_ids = [int(r["asset_id"]) for r in rows]
    issue_counts: dict[int, tuple[int, bool]] = {}
    evidence_conflicts: dict[int, int] = {}
    if asset_ids:
        issues = (
            db.query(DataQualityIssue)
            .filter(
                DataQualityIssue.asset_id.in_(asset_ids),
                DataQualityIssue.resolution_status.in_(["Open", "In Review"]),
            )
            .all()
        )
        for iss in issues:
            if iss.asset_id is not None:
                cnt, crit = issue_counts.get(iss.asset_id, (0, False))
                issue_counts[iss.asset_id] = (cnt + 1, crit or iss.severity == "Critical")

        assets_loaded = db.query(UtilityAsset).filter(UtilityAsset.id.in_(asset_ids)).all()
        for a in assets_loaded:
            evidence_conflicts[a.id] = sum(
                1 for e in a.evidence_records if e.status_assigned == "Conflicting"
            )

    intersecting_count = 0
    nearby_count = 0
    uncertain_count = 0
    conflicting_count = 0
    highest_priority = 0.0
    conflict_models: list[AssessmentConflict] = []

    for row in rows:
        is_hit = bool(row["is_intersecting"])
        dist_m = 0.0 if is_hit else float(row["distance_m"] or 0.0)
        rel_type = "Intersecting" if is_hit else "Nearby Buffer"
        if is_hit:
            intersecting_count += 1
        else:
            nearby_count += 1

        ver_status = str(row["verification_status"])
        if ver_status in {"Unverified", "Unknown", "Approximate"}:
            uncertain_count += 1
        if ver_status == "Conflicting":
            conflicting_count += 1

        aid = int(row["asset_id"])
        open_cnt, has_crit = issue_counts.get(aid, (0, False))
        p_result = calculate_priority_score(
            verification_status=ver_status,
            utility_type_code=str(row["utility_type_code"]),
            open_issue_count=open_cnt,
            has_critical_issue=has_crit,
            installation_year=row["installation_year"],
            recorded_depth_m=row["recorded_depth_m"],
            evidence_conflict_count=evidence_conflicts.get(aid, 0),
            distance_to_excavation_m=dist_m,
            weights=weights,
        )
        p_score = float(p_result["priority_score"])
        highest_priority = max(highest_priority, p_score)

        explanation = (
            f"Direct spatial intersection with proposed excavation footprint ({ver_status} record)."
            if is_hit
            else f"Located {dist_m:.2f} m outside polygon within {buffer_distance_m:.1f} m review buffer ({ver_status} record)."
        )
        if row["recorded_depth_m"] is None:
            explanation += " Recorded burial depth is missing."

        conflict_models.append(
            AssessmentConflict(
                asset_id=aid,
                asset_uid_ref=str(row["asset_uid"]),
                asset_name=str(row["name"]),
                relationship_type=rel_type,
                distance_m=dist_m,
                utility_type=str(row["utility_type_code"]),
                verification_status=ver_status,
                priority_score=p_score,
                priority_category=str(p_result["priority_category"]),
                explanation=explanation,
            )
        )

    if intersecting_count == 0 and nearby_count == 0:
        summary = (
            f"Record screening across {area_sqm:.1f} m² (buffer {buffer_distance_m:.0f} m) "
            "identified 0 intersecting or nearby utility records in currently loaded data. "
            "This does NOT confirm absence of underground infrastructure."
        )
    else:
        summary = (
            f"Record screening across {area_sqm:.1f} m² (buffer {buffer_distance_m:.0f} m) "
            f"flagged {intersecting_count} intersecting and {nearby_count} nearby utility record(s), "
            f"including {conflicting_count} conflicting and {uncertain_count} uncertain/unverified record(s). "
            f"Highest heuristic inspection priority score: {highest_priority:.1f}/100."
        )

    assessment_uid = f"EXC-{uuid.uuid4().hex[:8].upper()}"
    assessment = ExcavationAssessment(
        assessment_uid=assessment_uid,
        name=name.strip(),
        description=description,
        polygon_geom=from_shape(poly, srid=4326),
        buffer_distance_m=float(buffer_distance_m),
        area_sqm=area_sqm,
        intersecting_count=intersecting_count,
        nearby_count=nearby_count,
        uncertain_count=uncertain_count,
        conflicting_count=conflicting_count,
        highest_priority_score=highest_priority,
        summary=summary,
        safety_warning=settings.SAFETY_WARNING,
        is_synthetic=is_synthetic,
        created_by_id=user.id if user else None,
        conflicts=conflict_models,
    )
    db.add(assessment)
    db.flush()

    if intersecting_count > 0 or conflicting_count > 0:
        db.add(
            Notification(
                title=f"Excavation Screening Alert: {assessment.name}",
                message=(
                    f"{assessment_uid} flagged {intersecting_count} intersecting and "
                    f"{conflicting_count} conflicting record(s). Field locating required."
                ),
                category="excavation",
                severity="critical" if conflicting_count > 0 else "warning",
                link_path="/excavation-planner",
            )
        )

    db.commit()
    db.refresh(assessment)
    return assessment


def serialize_assessment(db: Session, assessment: ExcavationAssessment) -> dict[str, Any]:
    geojson_str = db.execute(
        text("SELECT ST_AsGeoJSON(polygon_geom) FROM excavation_assessments WHERE id = :id"),
        {"id": assessment.id},
    ).scalar()
    poly_geojson = json.loads(geojson_str) if geojson_str else {}
    return {
        "id": assessment.id,
        "assessment_uid": assessment.assessment_uid,
        "name": assessment.name,
        "description": assessment.description,
        "polygon_geojson": poly_geojson,
        "buffer_distance_m": assessment.buffer_distance_m,
        "area_sqm": assessment.area_sqm,
        "intersecting_count": assessment.intersecting_count,
        "nearby_count": assessment.nearby_count,
        "uncertain_count": assessment.uncertain_count,
        "conflicting_count": assessment.conflicting_count,
        "highest_priority_score": assessment.highest_priority_score,
        "summary": assessment.summary,
        "safety_warning": assessment.safety_warning,
        "is_synthetic": assessment.is_synthetic,
        "created_at": assessment.created_at,
        "conflicts": [
            {
                "id": c.id,
                "asset_id": c.asset_id,
                "asset_uid_ref": c.asset_uid_ref,
                "asset_name": c.asset_name,
                "relationship_type": c.relationship_type,
                "distance_m": c.distance_m,
                "utility_type": c.utility_type,
                "verification_status": c.verification_status,
                "priority_score": c.priority_score,
                "priority_category": c.priority_category,
                "explanation": c.explanation,
            }
            for c in sorted(
                assessment.conflicts,
                key=lambda x: (0 if x.relationship_type == "Intersecting" else 1, x.distance_m),
            )
        ],
    }
