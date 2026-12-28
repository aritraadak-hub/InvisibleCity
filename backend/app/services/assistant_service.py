"""Rule-based data intelligence assistant grounded strictly in database records.

Never fabricates asset data and never declares any excavation safe.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.domain import (
    DataQualityIssue,
    DataSource,
    ExcavationAssessment,
    InspectionTask,
    UtilityAsset,
)


def answer_question(db: Session, question: str) -> dict[str, Any]:
    q = question.lower().strip()
    highlights: list[dict[str, Any]] = []
    links: list[dict[str, str]] = []

    if any(k in q for k in ["missing depth", "depth", "burial"]):
        assets = (
            db.query(UtilityAsset)
            .filter(UtilityAsset.recorded_depth_m.is_(None))
            .order_by(UtilityAsset.asset_uid)
            .all()
        )
        highlights = [
            {
                "asset_uid": a.asset_uid,
                "name": a.name,
                "utility": a.utility_type.name if a.utility_type else "Unknown",
                "status": a.verification_status,
            }
            for a in assets[:10]
        ]
        answer = (
            f"There are currently {len(assets)} utility record(s) missing recorded burial depth. "
            + (
                f"Examples include {', '.join(a.asset_uid for a in assets[:5])}."
                if assets
                else "All current utility records include a recorded depth."
            )
        )
        links = [{"label": "Open Utility Assets", "path": "/assets"}]

    elif any(k in q for k in ["conflicting", "conflict", "discrepancy"]):
        assets = (
            db.query(UtilityAsset)
            .filter(UtilityAsset.verification_status == "Conflicting")
            .all()
        )
        highlights = [
            {
                "asset_uid": a.asset_uid,
                "name": a.name,
                "utility": a.utility_type.name if a.utility_type else "Unknown",
                "ward": a.ward_zone or "-",
            }
            for a in assets[:10]
        ]
        answer = (
            f"{len(assets)} utility asset record(s) are currently flagged as 'Conflicting' due to "
            "discrepancies across contributing sources. These require reconciliation and field locating."
        )
        links = [{"label": "Uncertainty Analysis", "path": "/uncertainty"}]

    elif any(k in q for k in ["need verification", "unverified", "unknown", "verify"]):
        assets = (
            db.query(UtilityAsset)
            .filter(UtilityAsset.verification_status.in_(["Unverified", "Unknown", "Conflicting"]))
            .all()
        )
        counts = Counter(a.verification_status for a in assets)
        highlights = [
            {"status": k, "count": v} for k, v in counts.most_common()
        ]
        answer = (
            f"{len(assets)} asset record(s) require verification: "
            f"{counts.get('Conflicting', 0)} Conflicting, "
            f"{counts.get('Unverified', 0)} Unverified, "
            f"{counts.get('Unknown', 0)} Unknown."
        )
        links = [
            {"label": "Uncertainty Analysis", "path": "/uncertainty"},
            {"label": "Inspection Priorities", "path": "/inspection-priorities"},
        ]

    elif any(k in q for k in ["excavation", "assessment", "latest", "dig"]):
        latest = (
            db.query(ExcavationAssessment)
            .order_by(ExcavationAssessment.created_at.desc())
            .first()
        )
        if latest:
            answer = (
                f"Latest excavation screening '{latest.name}' ({latest.assessment_uid}): "
                f"{latest.area_sqm:.1f} m² footprint with {latest.buffer_distance_m:.0f} m buffer. "
                f"Flagged {latest.intersecting_count} intersecting and {latest.nearby_count} nearby record(s) "
                f"({latest.conflicting_count} conflicting, {latest.uncertain_count} uncertain). "
                f"Highest heuristic priority score: {latest.highest_priority_score:.1f}/100."
            )
            highlights = [
                {
                    "asset_uid": c.asset_uid_ref,
                    "relationship": c.relationship_type,
                    "distance_m": c.distance_m,
                    "status": c.verification_status,
                }
                for c in latest.conflicts[:8]
            ]
        else:
            answer = "No excavation screening assessments have been recorded in the database yet."
        links = [{"label": "Excavation Planner", "path": "/excavation-planner"}]

    elif any(k in q for k in ["source", "quality", "issue"]):
        issues = (
            db.query(DataQualityIssue)
            .filter(DataQualityIssue.resolution_status.in_(["Open", "In Review"]))
            .all()
        )
        source_counter: Counter[str] = Counter()
        for iss in issues:
            if iss.asset and iss.asset.source:
                source_counter[iss.asset.source.name] += 1
            else:
                source_counter["Unlinked / No Provenance"] += 1
        top_sources = source_counter.most_common(5)
        highlights = [{"data_source": s, "open_issues": c} for s, c in top_sources]
        if top_sources:
            top_str = ", ".join(f"{s} ({c})" for s, c in top_sources[:3])
            answer = (
                f"Across {len(issues)} open data quality issue(s), the top contributing data sources are: "
                f"{top_str}."
            )
        else:
            answer = "No open data quality issues are currently recorded."
        links = [
            {"label": "Data Quality", "path": "/data-quality"},
            {"label": "Data Sources", "path": "/data-sources"},
        ]

    elif any(k in q for k in ["priority", "inspection", "critical", "task"]):
        tasks = (
            db.query(InspectionTask)
            .order_by(InspectionTask.priority_score.desc())
            .limit(8)
            .all()
        )
        highlights = [
            {
                "task_uid": t.task_uid,
                "title": t.title,
                "score": t.priority_score,
                "category": t.priority_category,
                "status": t.status,
            }
            for t in tasks
        ]
        crit = sum(1 for t in tasks if t.priority_category in {"Critical", "High"})
        answer = (
            f"Showing top {len(tasks)} inspection tasks ordered by heuristic priority score "
            f"({crit} Critical/High in top results)."
        )
        links = [{"label": "Inspection Priorities", "path": "/inspection-priorities"}]

    elif any(k in q for k in ["safe", "clearance", "can i dig", "absent"]):
        answer = (
            "InvisibleCity cannot declare any excavation site safe or confirm the absence of "
            "underground utilities. It is strictly a record-based screening and uncertainty tool."
        )
        links = [{"label": "Excavation Planner", "path": "/excavation-planner"}]

    else:
        total_assets = db.query(UtilityAsset).count()
        open_issues = (
            db.query(DataQualityIssue)
            .filter(DataQualityIssue.resolution_status.in_(["Open", "In Review"]))
            .count()
        )
        conflicting = (
            db.query(UtilityAsset)
            .filter(UtilityAsset.verification_status == "Conflicting")
            .count()
        )
        sources_cnt = db.query(DataSource).count()
        answer = (
            f"Current database snapshot: {total_assets} utility assets across {sources_cnt} data source(s), "
            f"{open_issues} open quality issue(s), and {conflicting} conflicting record(s). "
            "Try asking: 'Which utility records have missing depth?', 'Which assets need verification?', "
            "'Summarize the latest excavation assessment.', or 'Which data sources contain the most quality issues?'"
        )
        links = [{"label": "Dashboard", "path": "/"}]

    return {
        "answer": answer,
        "mode": "rule_based_sql",
        "data_highlights": highlights,
        "suggested_links": links,
        "safety_note": settings.SAFETY_WARNING,
    }
