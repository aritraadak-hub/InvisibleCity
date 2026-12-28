"""MapLibre GeoJSON, 3D Underground Explorer, and Cross-Section profile endpoints."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.config import settings
from app.core.exceptions import SpatialValidationError
from app.database.session import get_db
from app.models.domain import User
from app.services.geo_utils import (
    check_wgs84_bounds,
    parse_geojson_geometry,
    validate_geometry,
)

router = APIRouter(prefix="/map", tags=["Infrastructure Map"])


class CrossSectionRequest(BaseModel):
    line_geojson: dict[str, Any]
    buffer_m: float = Field(default=8.0, ge=0.5, le=100.0)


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
        clauses.append(
            "(ua.asset_uid ILIKE :q OR ua.name ILIKE :q OR COALESCE(ua.ward_zone,'') ILIKE :q)"
        )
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
            ua.updated_at,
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
                    "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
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


@router.get("/underground")
def get_underground_3d_data(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("assets:read")),
) -> dict[str, Any]:
    """Return local metric-projected utility geometry for the 3D Underground Explorer.

    Uses PostGIS ST_Transform(..., EPSG:32643) centered around the dataset centroid.
    Never invents depths for missing-depth records (`recorded_depth_m = None`, `depth_known = False`).
    """
    metric_srid = settings.METRIC_SRID
    rows = db.execute(
        text(
            """
            WITH projected AS (
                SELECT
                    ua.id,
                    ua.asset_uid,
                    ua.name,
                    ut.code AS utility_type,
                    ut.name AS utility_name,
                    ut.color,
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
                    ST_Transform(ua.geometry, :metric_srid) AS geom_m
                FROM utility_assets ua
                JOIN utility_types ut ON ut.id = ua.utility_type_id
                LEFT JOIN data_sources ds ON ds.id = ua.source_id
                WHERE ua.geometry IS NOT NULL AND ST_IsValid(ua.geometry)
            ),
            origin AS (
                SELECT
                    COALESCE(AVG(ST_X(ST_Centroid(geom_m))), 0) AS cx,
                    COALESCE(AVG(ST_Y(ST_Centroid(geom_m))), 0) AS cy
                FROM projected
            )
            SELECT
                p.id,
                p.asset_uid,
                p.name,
                p.utility_type,
                p.utility_name,
                p.color,
                p.verification_status,
                p.confidence_score,
                p.recorded_depth_m,
                p.diameter_mm,
                p.material,
                p.condition,
                p.installation_year,
                p.ward_zone,
                p.source_name,
                p.source_reference,
                p.is_synthetic,
                ST_AsGeoJSON(ST_Translate(p.geom_m, -o.cx, -o.cy)) AS local_geojson,
                o.cx AS origin_easting,
                o.cy AS origin_northing
            FROM projected p
            CROSS JOIN origin o
            ORDER BY p.id;
            """
        ),
        {"metric_srid": metric_srid},
    ).mappings().all()

    assets_3d: list[dict[str, Any]] = []
    min_x = max_x = min_y = max_y = 0.0
    max_depth = 0.0
    unknown_depth_count = 0

    for idx, r in enumerate(rows):
        geom = json.loads(r["local_geojson"]) if r["local_geojson"] else None
        if not geom:
            continue
        coords: list[list[float]] = []
        if geom["type"] == "LineString":
            coords = geom["coordinates"]
        elif geom["type"] == "MultiLineString" and geom["coordinates"]:
            coords = geom["coordinates"][0]
        elif geom["type"] == "Point":
            coords = [geom["coordinates"]]

        for pt in coords:
            x, y = float(pt[0]), float(pt[1])
            if idx == 0 and pt == coords[0]:
                min_x = max_x = x
                min_y = max_y = y
            else:
                min_x = min(min_x, x)
                max_x = max(max_x, x)
                min_y = min(min_y, y)
                max_y = max(max_y, y)

        depth = r["recorded_depth_m"]
        depth_known = depth is not None
        if depth_known:
            max_depth = max(max_depth, float(depth))
        else:
            unknown_depth_count += 1

        assets_3d.append(
            {
                "id": r["id"],
                "asset_uid": r["asset_uid"],
                "name": r["name"],
                "utility_type": r["utility_type"],
                "utility_name": r["utility_name"],
                "color": r["color"],
                "verification_status": r["verification_status"],
                "confidence_score": r["confidence_score"],
                "recorded_depth_m": float(depth) if depth_known else None,
                "depth_known": depth_known,
                "diameter_mm": float(r["diameter_mm"]) if r["diameter_mm"] is not None else None,
                "material": r["material"],
                "condition": r["condition"],
                "installation_year": r["installation_year"],
                "ward_zone": r["ward_zone"],
                "source_name": r["source_name"],
                "source_reference": r["source_reference"],
                "is_synthetic": r["is_synthetic"],
                "local_coords": [[round(float(p[0]), 2), round(float(p[1]), 2)] for p in coords],
            }
        )

    return {
        "metric_srid": metric_srid,
        "bounds": {
            "min_x": round(min_x, 1),
            "max_x": round(max_x, 1),
            "min_y": round(min_y, 1),
            "max_y": round(max_y, 1),
            "width_m": round(max_x - min_x, 1),
            "height_m": round(max_y - min_y, 1),
        },
        "max_recorded_depth_m": round(max_depth, 2),
        "total_assets": len(assets_3d),
        "unknown_depth_count": unknown_depth_count,
        "assets": assets_3d,
        "disclaimer": (
            "3D subsurface visualization displays recorded utility positions and depths from "
            "available records (synthetic Navapur dataset). Assets missing recorded depth are "
            "flagged explicitly and rendered on a schematic unknown-depth plane — depths are never invented."
        ),
    }


@router.post("/cross-section")
def compute_cross_section(
    payload: CrossSectionRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("assets:read")),
) -> dict[str, Any]:
    """Compute a subsurface cross-section profile along a drawn GeoJSON LineString."""
    try:
        geom = validate_geometry(parse_geojson_geometry(payload.line_geojson))
    except SpatialValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if geom.geom_type != "LineString":
        raise HTTPException(status_code=400, detail="Cross-section transect must be a LineString.")
    if not check_wgs84_bounds(geom):
        raise HTTPException(status_code=400, detail="Transect coordinates must be valid WGS84 lon/lat.")

    line_wkt = geom.wkt
    metric_srid = settings.METRIC_SRID

    total_len_m = db.execute(
        text("SELECT ROUND(ST_Length(ST_Transform(ST_SetSRID(ST_GeomFromText(:wkt), 4326), :srid))::numeric, 2)::float"),
        {"wkt": line_wkt, "srid": metric_srid},
    ).scalar() or 0.0

    if total_len_m < 1.0:
        raise HTTPException(status_code=400, detail="Draw a transect line at least 1 meter long.")

    rows = db.execute(
        text(
            """
            WITH transect AS (
                SELECT ST_Transform(ST_SetSRID(ST_GeomFromText(:wkt), 4326), :srid) AS line_m
            )
            SELECT
                ua.id,
                ua.asset_uid,
                ua.name,
                ut.code AS utility_type,
                ut.name AS utility_name,
                ut.color,
                ua.verification_status,
                ua.recorded_depth_m,
                ua.diameter_mm,
                ua.material,
                ua.condition,
                ds.name AS source_name,
                ST_Intersects(ST_Transform(ua.geometry, :srid), t.line_m) AS is_intersecting,
                ROUND(ST_Distance(ST_Transform(ua.geometry, :srid), t.line_m)::numeric, 2)::float AS offset_m,
                ROUND(
                    (
                        ST_LineLocatePoint(
                            t.line_m,
                            CASE
                                WHEN ST_Intersects(ST_Transform(ua.geometry, :srid), t.line_m)
                                THEN ST_PointOnSurface(ST_Intersection(ST_Transform(ua.geometry, :srid), t.line_m))
                                ELSE ST_ClosestPoint(t.line_m, ST_Transform(ua.geometry, :srid))
                            END
                        ) * ST_Length(t.line_m)
                    )::numeric,
                    2
                )::float AS chainage_m
            FROM utility_assets ua
            JOIN utility_types ut ON ut.id = ua.utility_type_id
            LEFT JOIN data_sources ds ON ds.id = ua.source_id
            CROSS JOIN transect t
            WHERE ua.geometry IS NOT NULL
              AND ST_IsValid(ua.geometry)
              AND ST_DWithin(ST_Transform(ua.geometry, :srid), t.line_m, :buffer_m)
            ORDER BY chainage_m ASC, offset_m ASC;
            """
        ),
        {"wkt": line_wkt, "srid": metric_srid, "buffer_m": float(payload.buffer_m)},
    ).mappings().all()

    items: list[dict[str, Any]] = []
    for r in rows:
        depth = r["recorded_depth_m"]
        status = str(r["verification_status"])
        if depth is None:
            depth_class = "unknown"
        elif status == "Verified":
            depth_class = "measured"
        else:
            depth_class = "approximate"

        items.append(
            {
                "asset_id": r["id"],
                "asset_uid": r["asset_uid"],
                "name": r["name"],
                "utility_type": r["utility_type"],
                "utility_name": r["utility_name"],
                "color": r["color"],
                "verification_status": status,
                "recorded_depth_m": float(depth) if depth is not None else None,
                "depth_classification": depth_class,
                "diameter_mm": float(r["diameter_mm"]) if r["diameter_mm"] is not None else None,
                "material": r["material"],
                "condition": r["condition"],
                "source_name": r["source_name"],
                "is_intersecting": bool(r["is_intersecting"]),
                "offset_m": float(r["offset_m"] or 0.0),
                "chainage_m": float(r["chainage_m"] or 0.0),
            }
        )

    return {
        "transect_length_m": float(total_len_m),
        "buffer_m": float(payload.buffer_m),
        "count": len(items),
        "utilities": items,
        "safety_warning": settings.SAFETY_WARNING,
    }
