"""Utility asset CRUD, search/filter/pagination, and evidence endpoints."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from geoalchemy2.shape import from_shape
from sqlalchemy import func, or_, text
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_permission
from app.core.config import settings
from app.core.exceptions import SpatialValidationError
from app.database.session import get_db
from app.models.domain import (
    AssetEvidence,
    DataQualityIssue,
    User,
    UtilityAsset,
    UtilityType,
)
from app.schemas.domain import (
    AssetEvidenceCreate,
    AssetEvidenceOut,
    MessageResponse,
    PaginatedAssetsResponse,
    UtilityAssetCreate,
    UtilityAssetOut,
    UtilityAssetUpdate,
    UtilityTypeOut,
)
from app.services.audit_service import log_audit_event
from app.services.geo_utils import (
    check_wgs84_bounds,
    compute_metric_length_m,
    parse_geojson_geometry,
    validate_geometry,
)

router = APIRouter(prefix="/assets", tags=["Utility Assets"])


def _serialize_asset(db: Session, asset: UtilityAsset, include_geojson: bool = True) -> UtilityAssetOut:
    geojson = None
    geom_type = None
    length_m = None
    if include_geojson and asset.geometry is not None:
        row = db.execute(
            text(
                """
                SELECT
                    ST_AsGeoJSON(geometry) AS gj,
                    ST_GeometryType(geometry) AS gt,
                    CASE
                        WHEN ST_GeometryType(geometry) IN ('ST_LineString', 'ST_MultiLineString')
                        THEN ROUND(ST_Length(ST_Transform(geometry, :metric_srid))::numeric, 2)::float
                        ELSE NULL
                    END AS len_m
                FROM utility_assets WHERE id = :id
                """
            ),
            {"id": asset.id, "metric_srid": settings.METRIC_SRID},
        ).mappings().first()
        if row:
            geojson = json.loads(row["gj"]) if row["gj"] else None
            geom_type = str(row["gt"]).replace("ST_", "") if row["gt"] else None
            length_m = row["len_m"]

    open_issues = (
        db.query(func.count(DataQualityIssue.id))
        .filter(
            DataQualityIssue.asset_id == asset.id,
            DataQualityIssue.resolution_status.in_(["Open", "In Review"]),
        )
        .scalar()
        or 0
    )

    return UtilityAssetOut(
        id=asset.id,
        asset_uid=asset.asset_uid,
        name=asset.name,
        utility_type_code=asset.utility_type.code if asset.utility_type else "other",
        utility_type_name=asset.utility_type.name if asset.utility_type else "Other",
        utility_color=asset.utility_type.color if asset.utility_type else "#94a3b8",
        geometry_geojson=geojson,
        geometry_type=geom_type,
        length_m=length_m,
        source_srid=asset.source_srid,
        installation_year=asset.installation_year,
        material=asset.material,
        diameter_mm=asset.diameter_mm,
        recorded_depth_m=asset.recorded_depth_m,
        condition=asset.condition,
        source_id=asset.source_id,
        source_name=asset.source.name if asset.source else None,
        source_reference=asset.source_reference,
        verification_status=asset.verification_status,
        confidence_score=asset.confidence_score,
        confidence_notes=asset.confidence_notes,
        ward_zone=asset.ward_zone,
        is_synthetic=asset.is_synthetic,
        notes=asset.notes,
        open_issue_count=int(open_issues),
        last_verified_at=asset.last_verified_at,
        created_at=asset.created_at,
        updated_at=asset.updated_at,
    )


@router.get("/types", response_model=list[UtilityTypeOut])
def list_utility_types(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("assets:read")),
) -> list[UtilityTypeOut]:
    return [UtilityTypeOut.model_validate(ut) for ut in db.query(UtilityType).order_by(UtilityType.id).all()]


@router.get("", response_model=PaginatedAssetsResponse)
def list_assets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    search: str | None = None,
    utility_type: str | None = None,
    verification_status: str | None = None,
    ward_zone: str | None = None,
    missing_depth: bool = False,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("assets:read")),
) -> PaginatedAssetsResponse:
    query = db.query(UtilityAsset).join(UtilityType)

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                UtilityAsset.asset_uid.ilike(term),
                UtilityAsset.name.ilike(term),
                UtilityAsset.material.ilike(term),
                UtilityAsset.ward_zone.ilike(term),
                UtilityAsset.source_reference.ilike(term),
            )
        )
    if utility_type and utility_type != "all":
        query = query.filter(UtilityType.code == utility_type)
    if verification_status and verification_status != "all":
        query = query.filter(UtilityAsset.verification_status == verification_status)
    if ward_zone and ward_zone != "all":
        query = query.filter(UtilityAsset.ward_zone == ward_zone)
    if missing_depth:
        query = query.filter(UtilityAsset.recorded_depth_m.is_(None))

    total = query.count()
    items = (
        query.options(joinedload(UtilityAsset.utility_type), joinedload(UtilityAsset.source))
        .order_by(UtilityAsset.updated_at.desc(), UtilityAsset.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    total_pages = max(1, math.ceil(total / page_size))

    # Batch-fetch GeoJSON, geometry type, length, and open issue counts in 2 queries
    ids = [a.id for a in items]
    geom_map: dict[int, tuple[dict | None, str | None, float | None]] = {}
    issue_map: dict[int, int] = {}
    if ids:
        g_rows = db.execute(
            text(
                """
                SELECT
                    id,
                    ST_AsGeoJSON(geometry) AS gj,
                    ST_GeometryType(geometry) AS gt,
                    CASE
                        WHEN ST_GeometryType(geometry) IN ('ST_LineString', 'ST_MultiLineString')
                        THEN ROUND(ST_Length(ST_Transform(geometry, :metric_srid))::numeric, 2)::float
                        ELSE NULL
                    END AS len_m
                FROM utility_assets
                WHERE id = ANY(:ids) AND geometry IS NOT NULL
                """
            ),
            {"ids": ids, "metric_srid": settings.METRIC_SRID},
        ).mappings().all()
        for r in g_rows:
            geom_map[int(r["id"])] = (
                json.loads(r["gj"]) if r["gj"] else None,
                str(r["gt"]).replace("ST_", "") if r["gt"] else None,
                r["len_m"],
            )
        i_rows = (
            db.query(DataQualityIssue.asset_id, func.count(DataQualityIssue.id))
            .filter(
                DataQualityIssue.asset_id.in_(ids),
                DataQualityIssue.resolution_status.in_(["Open", "In Review"]),
            )
            .group_by(DataQualityIssue.asset_id)
            .all()
        )
        for aid, cnt in i_rows:
            if aid is not None:
                issue_map[int(aid)] = int(cnt)

    serialized = [
        UtilityAssetOut(
            id=a.id,
            asset_uid=a.asset_uid,
            name=a.name,
            utility_type_code=a.utility_type.code if a.utility_type else "other",
            utility_type_name=a.utility_type.name if a.utility_type else "Other",
            utility_color=a.utility_type.color if a.utility_type else "#94a3b8",
            geometry_geojson=geom_map.get(a.id, (None, None, None))[0],
            geometry_type=geom_map.get(a.id, (None, None, None))[1],
            length_m=geom_map.get(a.id, (None, None, None))[2],
            source_srid=a.source_srid,
            installation_year=a.installation_year,
            material=a.material,
            diameter_mm=a.diameter_mm,
            recorded_depth_m=a.recorded_depth_m,
            condition=a.condition,
            source_id=a.source_id,
            source_name=a.source.name if a.source else None,
            source_reference=a.source_reference,
            verification_status=a.verification_status,
            confidence_score=a.confidence_score,
            confidence_notes=a.confidence_notes,
            ward_zone=a.ward_zone,
            is_synthetic=a.is_synthetic,
            notes=a.notes,
            open_issue_count=issue_map.get(a.id, 0),
            last_verified_at=a.last_verified_at,
            created_at=a.created_at,
            updated_at=a.updated_at,
        )
        for a in items
    ]

    return PaginatedAssetsResponse(
        items=serialized,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{asset_id}", response_model=UtilityAssetOut)
def get_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("assets:read")),
) -> UtilityAssetOut:
    asset = db.query(UtilityAsset).filter(UtilityAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Utility asset not found.")
    return _serialize_asset(db, asset)


@router.post("", response_model=UtilityAssetOut, status_code=status.HTTP_201_CREATED)
def create_asset(
    payload: UtilityAssetCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("assets:write")),
) -> UtilityAssetOut:
    if db.query(UtilityAsset).filter(UtilityAsset.asset_uid == payload.asset_uid.strip()).first():
        raise HTTPException(
            status_code=409,
            detail=f"Utility asset with ID '{payload.asset_uid}' already exists.",
        )

    ut = db.query(UtilityType).filter(UtilityType.code == payload.utility_type_code.lower()).first()
    if not ut:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown utility type '{payload.utility_type_code}'.",
        )

    geom_elem = None
    if payload.geometry_geojson is not None:
        try:
            shapely_geom = validate_geometry(parse_geojson_geometry(payload.geometry_geojson))
            if not check_wgs84_bounds(shapely_geom):
                raise SpatialValidationError(
                    "Geometry coordinates must be valid WGS84 lon/lat (EPSG:4326)."
                )
            geom_elem = from_shape(shapely_geom, srid=4326)
        except SpatialValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    asset = UtilityAsset(
        asset_uid=payload.asset_uid.strip(),
        name=payload.name.strip(),
        utility_type_id=ut.id,
        geometry=geom_elem,
        source_srid=payload.source_srid,
        installation_year=payload.installation_year,
        material=payload.material,
        diameter_mm=payload.diameter_mm,
        recorded_depth_m=payload.recorded_depth_m,
        condition=payload.condition,
        source_id=payload.source_id,
        source_reference=payload.source_reference,
        verification_status=payload.verification_status,
        confidence_score=payload.confidence_score,
        confidence_notes=payload.confidence_notes,
        ward_zone=payload.ward_zone,
        notes=payload.notes,
        is_synthetic=False,
        created_by_id=user.id,
        last_verified_at=datetime.now(timezone.utc)
        if payload.verification_status == "Verified"
        else None,
    )
    db.add(asset)
    db.flush()
    log_audit_event(
        db,
        action="asset_created",
        entity_type="utility_asset",
        entity_id=asset.asset_uid,
        user=user,
        details={"name": asset.name, "utility_type": ut.code},
    )
    db.commit()
    db.refresh(asset)
    return _serialize_asset(db, asset)


@router.put("/{asset_id}", response_model=UtilityAssetOut)
def update_asset(
    asset_id: int,
    payload: UtilityAssetUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("assets:write")),
) -> UtilityAssetOut:
    asset = db.query(UtilityAsset).filter(UtilityAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Utility asset not found.")

    changed: list[str] = []
    data = payload.model_dump(exclude_unset=True)

    if "utility_type_code" in data:
        ut = (
            db.query(UtilityType)
            .filter(UtilityType.code == str(data.pop("utility_type_code")).lower())
            .first()
        )
        if not ut:
            raise HTTPException(status_code=400, detail="Invalid utility_type_code.")
        asset.utility_type_id = ut.id
        changed.append("utility_type_code")

    if "geometry_geojson" in data:
        gj = data.pop("geometry_geojson")
        if gj is None:
            asset.geometry = None
        else:
            try:
                shapely_geom = validate_geometry(parse_geojson_geometry(gj))
                if not check_wgs84_bounds(shapely_geom):
                    raise SpatialValidationError("Geometry must be valid WGS84 lon/lat.")
                asset.geometry = from_shape(shapely_geom, srid=4326)
            except SpatialValidationError as exc:
                raise HTTPException(status_code=400, detail=str(exc))
        changed.append("geometry")

    for field, value in data.items():
        setattr(asset, field, value)
        changed.append(field)

    if data.get("verification_status") == "Verified":
        asset.last_verified_at = datetime.now(timezone.utc)

    log_audit_event(
        db,
        action="asset_updated",
        entity_type="utility_asset",
        entity_id=asset.asset_uid,
        user=user,
        details={"updated_fields": changed},
    )
    db.commit()
    db.refresh(asset)
    return _serialize_asset(db, asset)


@router.delete("/{asset_id}", response_model=MessageResponse)
def delete_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("assets:delete")),
) -> MessageResponse:
    asset = db.query(UtilityAsset).filter(UtilityAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Utility asset not found.")
    uid = asset.asset_uid
    db.delete(asset)
    log_audit_event(
        db,
        action="asset_deleted",
        entity_type="utility_asset",
        entity_id=uid,
        user=user,
        details={"name": asset.name},
    )
    db.commit()
    return MessageResponse(message=f"Utility asset '{uid}' deleted.")


@router.get("/{asset_id}/evidence", response_model=list[AssetEvidenceOut])
def list_asset_evidence(
    asset_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("assets:read")),
) -> list[AssetEvidenceOut]:
    asset = db.query(UtilityAsset).filter(UtilityAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Utility asset not found.")
    return [
        AssetEvidenceOut(
            id=ev.id,
            asset_id=ev.asset_id,
            source_id=ev.source_id,
            source_name=ev.source.name if ev.source else None,
            evidence_type=ev.evidence_type,
            status_assigned=ev.status_assigned,
            reported_depth_m=ev.reported_depth_m,
            reported_material=ev.reported_material,
            summary=ev.summary,
            observed_date=ev.observed_date,
            created_at=ev.created_at,
        )
        for ev in asset.evidence_records
    ]


@router.post("/{asset_id}/evidence", response_model=AssetEvidenceOut, status_code=201)
def add_asset_evidence(
    asset_id: int,
    payload: AssetEvidenceCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("assets:write")),
) -> AssetEvidenceOut:
    asset = db.query(UtilityAsset).filter(UtilityAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Utility asset not found.")
    ev = AssetEvidence(
        asset_id=asset.id,
        source_id=payload.source_id,
        evidence_type=payload.evidence_type,
        status_assigned=payload.status_assigned,
        reported_depth_m=payload.reported_depth_m,
        reported_material=payload.reported_material,
        summary=payload.summary,
        observed_date=payload.observed_date or datetime.now(timezone.utc),
    )
    db.add(ev)
    log_audit_event(
        db,
        action="evidence_added",
        entity_type="utility_asset",
        entity_id=asset.asset_uid,
        user=user,
        details={"evidence_type": payload.evidence_type, "status": payload.status_assigned},
    )
    db.commit()
    db.refresh(ev)
    return AssetEvidenceOut(
        id=ev.id,
        asset_id=ev.asset_id,
        source_id=ev.source_id,
        source_name=ev.source.name if ev.source else None,
        evidence_type=ev.evidence_type,
        status_assigned=ev.status_assigned,
        reported_depth_m=ev.reported_depth_m,
        reported_material=ev.reported_material,
        summary=ev.summary,
        observed_date=ev.observed_date,
        created_at=ev.created_at,
    )
