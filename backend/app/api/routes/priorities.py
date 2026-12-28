"""Inspection priority scoring, configurable weights, and task queue endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload, selectinload

from app.api.deps import require_permission
from app.database.session import get_db
from app.models.domain import (
    DataQualityIssue,
    InspectionTask,
    ScoringConfig,
    User,
    UtilityAsset,
)
from app.schemas.domain import (
    InspectionPriorityItem,
    InspectionTaskCreate,
    InspectionTaskOut,
    InspectionTaskUpdate,
    ScoringConfigOut,
    ScoringConfigUpdate,
)
from app.services.audit_service import log_audit_event
from app.services.priority_engine import (
    DEFAULT_SCORING_WEIGHTS,
    METHODOLOGY_NOTE,
    calculate_priority_score,
    normalize_weights,
)

router = APIRouter(prefix="/priorities", tags=["Inspection Priorities"])


def _get_or_create_config(db: Session) -> ScoringConfig:
    cfg = db.query(ScoringConfig).filter(ScoringConfig.is_active.is_(True)).first()
    if not cfg:
        cfg = ScoringConfig(
            name="default",
            weights=DEFAULT_SCORING_WEIGHTS,
            stale_threshold_years=5,
            is_active=True,
        )
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


@router.get("/config", response_model=ScoringConfigOut)
def get_scoring_config(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("priorities:read")),
) -> ScoringConfigOut:
    cfg = _get_or_create_config(db)
    return ScoringConfigOut(
        id=cfg.id,
        name=cfg.name,
        weights=cfg.weights,
        stale_threshold_years=cfg.stale_threshold_years,
        is_active=cfg.is_active,
        updated_at=cfg.updated_at,
    )


@router.put("/config", response_model=ScoringConfigOut)
def update_scoring_config(
    payload: ScoringConfigUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("priorities:configure")),
) -> ScoringConfigOut:
    cfg = _get_or_create_config(db)
    cfg.weights = normalize_weights(payload.weights)
    cfg.stale_threshold_years = payload.stale_threshold_years
    cfg.updated_by_id = user.id
    cfg.updated_at = datetime.now(timezone.utc)
    log_audit_event(
        db,
        action="config_updated",
        entity_type="scoring_config",
        entity_id=cfg.name,
        user=user,
        details={"weights": cfg.weights, "stale_years": cfg.stale_threshold_years},
    )
    db.commit()
    db.refresh(cfg)
    return ScoringConfigOut(
        id=cfg.id,
        name=cfg.name,
        weights=cfg.weights,
        stale_threshold_years=cfg.stale_threshold_years,
        is_active=cfg.is_active,
        updated_at=cfg.updated_at,
    )


@router.get("/scores", response_model=list[InspectionPriorityItem])
def compute_live_priorities(
    limit: int = Query(50, ge=1, le=300),
    category: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("priorities:read")),
) -> list[InspectionPriorityItem]:
    cfg = _get_or_create_config(db)
    assets = (
        db.query(UtilityAsset)
        .options(
            joinedload(UtilityAsset.utility_type),
            selectinload(UtilityAsset.quality_issues),
            selectinload(UtilityAsset.evidence_records),
        )
        .all()
    )
    results: list[InspectionPriorityItem] = []
    for asset in assets:
        open_issues = [
            i for i in asset.quality_issues if i.resolution_status in {"Open", "In Review"}
        ]
        has_crit = any(i.severity == "Critical" for i in open_issues)
        conflict_cnt = sum(
            1 for e in asset.evidence_records if e.status_assigned == "Conflicting"
        )
        scored = calculate_priority_score(
            verification_status=asset.verification_status,
            utility_type_code=asset.utility_type.code if asset.utility_type else "other",
            open_issue_count=len(open_issues),
            has_critical_issue=has_crit,
            installation_year=asset.installation_year,
            recorded_depth_m=asset.recorded_depth_m,
            evidence_conflict_count=conflict_cnt,
            weights=cfg.weights,
        )
        if category and category != "all" and scored["priority_category"] != category:
            continue
        results.append(
            InspectionPriorityItem(
                asset_id=asset.id,
                asset_uid=asset.asset_uid,
                asset_name=asset.name,
                utility_type=asset.utility_type.name if asset.utility_type else "Other",
                verification_status=asset.verification_status,
                ward_zone=asset.ward_zone,
                **scored,
            )
        )
    results.sort(key=lambda r: r.priority_score, reverse=True)
    return results[:limit]


@router.get("/tasks", response_model=list[InspectionTaskOut])
def list_tasks(
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("priorities:read")),
) -> list[InspectionTaskOut]:
    q = db.query(InspectionTask).options(
        joinedload(InspectionTask.asset),
        joinedload(InspectionTask.assigned_to),
    )
    if status_filter and status_filter != "all":
        q = q.filter(InspectionTask.status == status_filter)
    tasks = q.order_by(InspectionTask.priority_score.desc(), InspectionTask.id.desc()).all()
    return [
        InspectionTaskOut(
            id=t.id,
            task_uid=t.task_uid,
            title=t.title,
            asset_id=t.asset_id,
            asset_uid_ref=t.asset.asset_uid if t.asset else None,
            assessment_id=t.assessment_id,
            priority_score=t.priority_score,
            priority_category=t.priority_category,
            contributing_factors=t.contributing_factors,
            recommended_actions=t.recommended_actions,
            status=t.status,
            assigned_to_id=t.assigned_to_id,
            assigned_to_email=t.assigned_to.email if t.assigned_to else None,
            due_date=t.due_date,
            methodology_note=t.methodology_note,
            is_synthetic=t.is_synthetic,
            created_at=t.created_at,
            updated_at=t.updated_at,
        )
        for t in tasks
    ]


@router.post("/tasks", response_model=InspectionTaskOut, status_code=201)
def create_task(
    payload: InspectionTaskCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("priorities:write")),
) -> InspectionTaskOut:
    cfg = _get_or_create_config(db)
    score_val = 50.0
    category = "High"
    factors = []
    actions = ["Schedule field utility verification survey."]

    asset = None
    if payload.asset_id:
        asset = db.query(UtilityAsset).filter(UtilityAsset.id == payload.asset_id).first()
        if not asset:
            raise HTTPException(status_code=404, detail="Referenced asset not found.")
        open_issues = (
            db.query(DataQualityIssue)
            .filter(
                DataQualityIssue.asset_id == asset.id,
                DataQualityIssue.resolution_status.in_(["Open", "In Review"]),
            )
            .all()
        )
        scored = calculate_priority_score(
            verification_status=asset.verification_status,
            utility_type_code=asset.utility_type.code,
            open_issue_count=len(open_issues),
            has_critical_issue=any(i.severity == "Critical" for i in open_issues),
            installation_year=asset.installation_year,
            recorded_depth_m=asset.recorded_depth_m,
            weights=cfg.weights,
        )
        score_val = scored["priority_score"]
        category = scored["priority_category"]
        factors = scored["contributing_factors"]
        actions = scored["recommended_actions"]

    task = InspectionTask(
        task_uid=f"INS-{uuid.uuid4().hex[:8].upper()}",
        title=payload.title.strip(),
        asset_id=asset.id if asset else None,
        assessment_id=payload.assessment_id,
        priority_score=score_val,
        priority_category=category,
        contributing_factors=factors,
        recommended_actions=actions,
        status="Pending",
        due_date=payload.due_date,
        methodology_note=METHODOLOGY_NOTE,
    )
    db.add(task)
    db.flush()
    log_audit_event(
        db,
        action="inspection_task_created",
        entity_type="inspection_task",
        entity_id=task.task_uid,
        user=user,
        details={"title": task.title, "priority_score": task.priority_score},
    )
    db.commit()
    db.refresh(task)
    return InspectionTaskOut(
        id=task.id,
        task_uid=task.task_uid,
        title=task.title,
        asset_id=task.asset_id,
        asset_uid_ref=asset.asset_uid if asset else None,
        assessment_id=task.assessment_id,
        priority_score=task.priority_score,
        priority_category=task.priority_category,
        contributing_factors=task.contributing_factors,
        recommended_actions=task.recommended_actions,
        status=task.status,
        assigned_to_id=task.assigned_to_id,
        assigned_to_email=None,
        due_date=task.due_date,
        methodology_note=task.methodology_note,
        is_synthetic=task.is_synthetic,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


@router.patch("/tasks/{task_id}", response_model=InspectionTaskOut)
def update_task(
    task_id: int,
    payload: InspectionTaskUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("priorities:write")),
) -> InspectionTaskOut:
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Inspection task not found.")
    if payload.status:
        task.status = payload.status
    if payload.assigned_to_id is not None:
        task.assigned_to_id = payload.assigned_to_id
    if payload.due_date is not None:
        task.due_date = payload.due_date
    log_audit_event(
        db,
        action="inspection_task_updated",
        entity_type="inspection_task",
        entity_id=task.task_uid,
        user=user,
        details={"status": task.status},
    )
    db.commit()
    db.refresh(task)
    return InspectionTaskOut(
        id=task.id,
        task_uid=task.task_uid,
        title=task.title,
        asset_id=task.asset_id,
        asset_uid_ref=task.asset.asset_uid if task.asset else None,
        assessment_id=task.assessment_id,
        priority_score=task.priority_score,
        priority_category=task.priority_category,
        contributing_factors=task.contributing_factors,
        recommended_actions=task.recommended_actions,
        status=task.status,
        assigned_to_id=task.assigned_to_id,
        assigned_to_email=task.assigned_to.email if task.assigned_to else None,
        due_date=task.due_date,
        methodology_note=task.methodology_note,
        is_synthetic=task.is_synthetic,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )
