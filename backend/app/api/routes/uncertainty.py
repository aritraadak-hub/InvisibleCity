"""Uncertainty & evidence intelligence endpoints."""

from collections import Counter
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload, selectinload

from app.api.deps import require_permission
from app.database.session import get_db
from app.models.domain import User, UtilityAsset

router = APIRouter(prefix="/uncertainty", tags=["Uncertainty Analysis"])

STATUS_EXPLANATIONS = {
    "Verified": "Corroborated by recent GPR scan, trial-pit inspection, or certified as-built survey.",
    "Approximate": "Derived from compiled GIS/engineering records with estimated positional tolerance (±1.5–3 m).",
    "Conflicting": "Two or more source records disagree on alignment, depth, or material; requires reconciliation.",
    "Unverified": "Derived from permits, contractor sketches, or unconfirmed submissions without field verification.",
    "Unknown": "Legacy or incomplete record lacking provenance, depth, or reliable positional evidence.",
}


@router.get("/summary")
def uncertainty_summary(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("assets:read")),
) -> dict[str, Any]:
    assets = (
        db.query(UtilityAsset)
        .options(
            joinedload(UtilityAsset.utility_type),
            selectinload(UtilityAsset.evidence_records),
        )
        .all()
    )
    counts = Counter(a.verification_status for a in assets)

    avg_confidence: dict[str, float] = {}
    for status_name in STATUS_EXPLANATIONS:
        scores = [
            a.confidence_score
            for a in assets
            if a.verification_status == status_name and a.confidence_score is not None
        ]
        avg_confidence[status_name] = round(sum(scores) / len(scores), 1) if scores else 0.0

    # Matrix: utility type vs status
    matrix: dict[str, dict[str, Any]] = {}
    for a in assets:
        u_name = a.utility_type.name if a.utility_type else "Other"
        if u_name not in matrix:
            matrix[u_name] = {
                "utility": u_name,
                "Verified": 0,
                "Approximate": 0,
                "Conflicting": 0,
                "Unverified": 0,
                "Unknown": 0,
            }
        matrix[u_name][a.verification_status] = matrix[u_name].get(a.verification_status, 0) + 1

    conflicting_assets = [
        {
            "id": a.id,
            "asset_uid": a.asset_uid,
            "name": a.name,
            "utility_type": a.utility_type.name if a.utility_type else "Other",
            "ward_zone": a.ward_zone,
            "confidence_score": a.confidence_score,
            "confidence_notes": a.confidence_notes,
            "evidence_count": len(a.evidence_records),
            "evidence_summaries": [
                {
                    "evidence_type": e.evidence_type,
                    "status_assigned": e.status_assigned,
                    "reported_depth_m": e.reported_depth_m,
                    "summary": e.summary,
                }
                for e in a.evidence_records
            ],
        }
        for a in assets
        if a.verification_status == "Conflicting"
    ]

    return {
        "total_assets": len(assets),
        "statuses": [
            {
                "status": st,
                "count": counts.get(st, 0),
                "percentage": round((counts.get(st, 0) / len(assets) * 100.0), 1) if assets else 0.0,
                "avg_confidence": avg_confidence[st],
                "explanation": desc,
            }
            for st, desc in STATUS_EXPLANATIONS.items()
        ],
        "utility_uncertainty_matrix": list(matrix.values()),
        "conflicting_records": conflicting_assets,
        "guidance": (
            "Estimated, approximate, unverified, and conflicting utility records must NEVER be "
            "presented or interpreted as verified field facts."
        ),
    }
