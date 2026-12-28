"""Data sources management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.database.session import get_db
from app.models.domain import DataQualityIssue, DataSource, User, UtilityAsset
from app.schemas.domain import DataSourceCreate, DataSourceOut
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/sources", tags=["Data Sources"])


@router.get("", response_model=list[DataSourceOut])
def list_sources(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("sources:read")),
) -> list[DataSourceOut]:
    sources = db.query(DataSource).order_by(DataSource.name).all()
    asset_counts = dict(
        db.query(UtilityAsset.source_id, func.count(UtilityAsset.id))
        .filter(UtilityAsset.source_id.is_not(None))
        .group_by(UtilityAsset.source_id)
        .all()
    )
    issue_counts = dict(
        db.query(UtilityAsset.source_id, func.count(DataQualityIssue.id))
        .join(DataQualityIssue, DataQualityIssue.asset_id == UtilityAsset.id)
        .filter(
            UtilityAsset.source_id.is_not(None),
            DataQualityIssue.resolution_status.in_(["Open", "In Review"]),
        )
        .group_by(UtilityAsset.source_id)
        .all()
    )
    return [
        DataSourceOut(
            id=s.id,
            code=s.code,
            name=s.name,
            source_type=s.source_type,
            provider=s.provider,
            reliability_rating=s.reliability_rating,
            crs_code=s.crs_code,
            survey_date=s.survey_date,
            ingestion_date=s.ingestion_date,
            coverage_area=s.coverage_area,
            notes=s.notes,
            is_synthetic=s.is_synthetic,
            asset_count=int(asset_counts.get(s.id, 0)),
            open_issue_count=int(issue_counts.get(s.id, 0)),
            created_at=s.created_at,
        )
        for s in sources
    ]


@router.post("", response_model=DataSourceOut, status_code=status.HTTP_201_CREATED)
def create_source(
    payload: DataSourceCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("sources:write")),
) -> DataSourceOut:
    if db.query(DataSource).filter(DataSource.code == payload.code.strip()).first():
        raise HTTPException(
            status_code=409, detail=f"Data source code '{payload.code}' already exists."
        )
    src = DataSource(
        code=payload.code.strip(),
        name=payload.name.strip(),
        source_type=payload.source_type,
        provider=payload.provider,
        reliability_rating=payload.reliability_rating,
        crs_code=payload.crs_code,
        survey_date=payload.survey_date,
        coverage_area=payload.coverage_area,
        notes=payload.notes,
        is_synthetic=False,
    )
    db.add(src)
    db.flush()
    log_audit_event(
        db,
        action="source_created",
        entity_type="data_source",
        entity_id=src.code,
        user=user,
        details={"name": src.name},
    )
    db.commit()
    db.refresh(src)
    return DataSourceOut(
        id=src.id,
        code=src.code,
        name=src.name,
        source_type=src.source_type,
        provider=src.provider,
        reliability_rating=src.reliability_rating,
        crs_code=src.crs_code,
        survey_date=src.survey_date,
        ingestion_date=src.ingestion_date,
        coverage_area=src.coverage_area,
        notes=src.notes,
        is_synthetic=src.is_synthetic,
        asset_count=0,
        open_issue_count=0,
        created_at=src.created_at,
    )
