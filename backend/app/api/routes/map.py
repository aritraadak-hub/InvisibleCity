"""MapLibre GeoJSON feature feed endpoints."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.database.session import get_db
from app.models.domain import User

router = APIRouter(prefix="/map", tags=["Infrastructure Map"])


@router.get("/features")
def get_map_features(
    utility_types: str | None = Query(
        None, description="Comma-separated utility type codes (e.g. water,sewer)"
    ),
    verification_status: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("assets:read")),
) -> dict[str, Any]:
    """Return PostGIS-backed GeoJSON FeatureCollection for MapLibre GL JS."""
    clauses = ["ua.geometry IS NOT NULL", "ST_IsValid(ua.geometry)"]
    params: dict[str, Any] = {}

    if utility_types:
        codes = [c.strip().lower() for c in utility_types.split(",") if c.strip()]
        if codes:
            clauses.append("ut.code = ANY(:codes)")
            params["codes"] = codes

    if verification_status and verification_status != "all":
        clauses.append("ua.verification_status = :vstatus")
        params["vstatus"] = verification_status

    if search and search.strip():
        clauses.append("(ua.asset_uid ILIKE :q OR ua.name ILIKE :q OR COALESCE(ua.ward_zone,'') ILIKE :q)")
        params["q"] = f"%{search.strip()}%"

    where_sql = " AND ".join(clauses)
    sql = text(
        f"""
        SELECT
            ua.id,
            ua.asset_uid,
            ua.name,
            ut.code AS utility_type,
            ut.name AS utility_name,
            ut.color AS color,
            ua.verification_status,
            ua.confidence_score,
            ua.recorded_depth_m,
            ua.diameter_mm,
            ua.material,
            ua.condition,
            ua.installation_year,
            ua.ward_zone,
            ua.source_reference,
            ua.is_synthetic,
            ds.name AS source_name,
            ST_AsGeoJSON(ua.geometry) AS geojson,
            (
                SELECT COUNT(*)::int FROM data_quality_issues dqi
                WHERE dqi.asset_id = ua.id AND dqi.resolution_status IN ('Open','In Review')
            ) AS open_issue_count
        FROM utility_assets ua
        JOIN utility_types ut ON ut.id = ua.utility_type_id
        LEFT JOIN data_sources ds ON ds.id = ua.source_id
        WHERE {where_sql}
        ORDER BY ua.id;
        """
    )

    rows = db.execute(sql, params).mappings().all()
    features = []
    for row in rows:
        geom = json.loads(row["geojson"]) if row["geojson"] else None
        if not geom:
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": geom,
                "properties": {
                    "id": row["id"],
                    "asset_uid": row["asset_uid"],
                    "name": row["name"],
                    "utility_type": row["utility_type"],
                    "utility_name": row["utility_name"],
                    "color": row["color"],
                    "verification_status": row["verification_status"],
                    "confidence_score": row["confidence_score"],
                    "recorded_depth_m": row["recorded_depth_m"],
                    "diameter_mm": row["diameter_mm"],
                    "material": row["material"],
                    "condition": row["condition"],
                    "installation_year": row["installation_year"],
                    "ward_zone": row["ward_zone"],
                    "source_name": row["source_name"],
                    "source_reference": row["source_reference"],
                    "open_issue_count": row["open_issue_count"],
                    "is_synthetic": row["is_synthetic"],
                },
            }
        )

    return {
        "type": "FeatureCollection",
        "features": features,
        "count": len(features),
        "is_synthetic_notice": "Synthetic demonstration utility layer (Navapur fictional district).",
    }


@router.get("/excavations")
def get_map_excavations(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("excavation:read")),
) -> dict[str, Any]:
    rows = db.execute(
        text(
            """
            SELECT
                id,
                assessment_uid,
                name,
                buffer_distance_m,
                area_sqm,
                intersecting_count,
                nearby_count,
                conflicting_count,
                highest_priority_score,
                ST_AsGeoJSON(polygon_geom) AS geojson
            FROM excavation_assessments
            ORDER BY created_at DESC;
            """
        )
    ).mappings().all()

    features = [
        {
            "type": "Feature",
            "geometry": json.loads(r["geojson"]),
            "properties": {
                "id": r["id"],
                "assessment_uid": r["assessment_uid"],
                "name": r["name"],
                "buffer_distance_m": r["buffer_distance_m"],
                "area_sqm": r["area_sqm"],
                "intersecting_count": r["intersecting_count"],
                "nearby_count": r["nearby_count"],
                "conflicting_count": r["conflicting_count"],
                "highest_priority_score": r["highest_priority_score"],
            },
        }
        for r in rows
        if r["geojson"]
    ]
    return {"type": "FeatureCollection", "features": features}
