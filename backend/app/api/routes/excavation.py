"""Excavation planner screening endpoints backed by PostGIS."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_permission
from app.core.exceptions import SpatialValidationError
from app.database.session import get_db
from app.models.domain import ExcavationAssessment, User
from app.schemas.domain import ExcavationAssessmentCreate, ExcavationAssessmentOut
from app.services.audit_service import log_audit_event
from app.services.excavation_service import run_excavation_assessment, serialize_assessment

router = APIRouter(prefix="/excavation", tags=["Excavation Planner"])


@router.get("/assessments", response_model=list[ExcavationAssessmentOut])
def list_assessments(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("excavation:read")),
) -> list[ExcavationAssessmentOut]:
    items = (
        db.query(ExcavationAssessment)
        .options(selectinload(ExcavationAssessment.conflicts))
        .order_by(ExcavationAssessment.created_at.desc())
        .all()
    )
    return [ExcavationAssessmentOut(**serialize_assessment(db, a)) for a in items]


@router.get("/assessments/{assessment_id}", response_model=ExcavationAssessmentOut)
def get_assessment(
    assessment_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("excavation:read")),
) -> ExcavationAssessmentOut:
    item = (
        db.query(ExcavationAssessment)
        .filter(ExcavationAssessment.id == assessment_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Excavation assessment not found.")
    return ExcavationAssessmentOut(**serialize_assessment(db, item))


@router.post(
    "/assessments",
    response_model=ExcavationAssessmentOut,
    status_code=status.HTTP_201_CREATED,
)
def create_assessment(
    payload: ExcavationAssessmentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("excavation:create")),
) -> ExcavationAssessmentOut:
    try:
        assessment = run_excavation_assessment(
            db,
            name=payload.name,
            description=payload.description,
            polygon_geojson=payload.polygon_geojson,
            buffer_distance_m=payload.buffer_distance_m,
            user=user,
            is_synthetic=False,
        )
    except SpatialValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    log_audit_event(
        db,
        action="excavation_assessed",
        entity_type="excavation_assessment",
        entity_id=assessment.assessment_uid,
        user=user,
        details={
            "name": assessment.name,
            "buffer_m": assessment.buffer_distance_m,
            "intersecting": assessment.intersecting_count,
            "nearby": assessment.nearby_count,
            "conflicting": assessment.conflicting_count,
        },
    )
    db.commit()
    return ExcavationAssessmentOut(**serialize_assessment(db, assessment))
