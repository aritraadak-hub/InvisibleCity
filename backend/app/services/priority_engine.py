"""Explainable, deterministic heuristic inspection priority engine.

IMPORTANT: Priority scores are heuristic decision-support indices for scheduling
data verification and field locating — they are NOT validated physical risk predictions.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

DEFAULT_SCORING_WEIGHTS: dict[str, float] = {
    "uncertainty": 25.0,
    "quality_issues": 20.0,
    "record_age": 12.0,
    "conflicting_sources": 15.0,
    "missing_depth": 10.0,
    "utility_criticality": 8.0,
    "excavation_proximity": 10.0,
}

UNCERTAINTY_FACTOR_MAP: dict[str, float] = {
    "Verified": 0.05,
    "Approximate": 0.45,
    "Unverified": 0.78,
    "Unknown": 0.90,
    "Conflicting": 1.00,
}

UTILITY_CRITICALITY_MAP: dict[str, float] = {
    "electricity": 1.0,
    "water": 0.85,
    "sewer": 0.70,
    "telecom": 0.65,
    "stormwater": 0.55,
    "other": 0.50,
}

METHODOLOGY_NOTE = (
    "Heuristic inspection priority score (0-100) derived deterministically from record "
    "uncertainty, open data quality issues, record age, conflicting source evidence, "
    "missing depth information, utility criticality, and proximity to excavation polygons. "
    "This is NOT a validated physical risk prediction or excavation safety rating."
)


def normalize_weights(weights: dict[str, float] | None) -> dict[str, float]:
    """Merge caller weights with defaults and normalize safely to sum=100."""
    merged = dict(DEFAULT_SCORING_WEIGHTS)
    if weights:
        for k, v in weights.items():
            if k in merged and v is not None:
                merged[k] = max(0.0, float(v))
    total = sum(merged.values())
    if total <= 0:
        return dict(DEFAULT_SCORING_WEIGHTS)
    return {k: round((v / total) * 100.0, 2) for k, v in merged.items()}


def categorize_priority(score: float) -> str:
    if score >= 70.0:
        return "Critical"
    if score >= 50.0:
        return "High"
    if score >= 28.0:
        return "Medium"
    return "Low"


def calculate_priority_score(
    *,
    verification_status: str,
    utility_type_code: str,
    open_issue_count: int = 0,
    has_critical_issue: bool = False,
    installation_year: int | None = None,
    recorded_depth_m: float | None = None,
    evidence_conflict_count: int = 0,
    distance_to_excavation_m: float | None = None,
    weights: dict[str, float] | None = None,
    reference_year: int | None = None,
) -> dict[str, Any]:
    """Compute a deterministic, explainable inspection priority score (0-100)."""
    w = normalize_weights(weights)
    current_year = reference_year or datetime.now(timezone.utc).year

    # 1. Record uncertainty
    u_ratio = UNCERTAINTY_FACTOR_MAP.get(verification_status, 0.85)
    u_points = round(w["uncertainty"] * u_ratio, 2)

    # 2. Data quality issues
    if has_critical_issue:
        q_ratio = 1.0
    else:
        q_ratio = min(1.0, open_issue_count * 0.35)
    q_points = round(w["quality_issues"] * q_ratio, 2)

    # 3. Record age
    if installation_year is None:
        a_ratio = 0.70
        age_reason = "Installation year is unknown."
    else:
        age_years = max(0, current_year - installation_year)
        a_ratio = min(1.0, age_years / 30.0)
        age_reason = f"Asset age is approximately {age_years} years (installed {installation_year})."
    a_points = round(w["record_age"] * a_ratio, 2)

    # 4. Conflicting sources
    has_conflict = verification_status == "Conflicting" or evidence_conflict_count > 0
    c_ratio = 1.0 if verification_status == "Conflicting" else min(1.0, evidence_conflict_count * 0.5)
    c_points = round(w["conflicting_sources"] * c_ratio, 2)

    # 5. Missing depth information
    depth_missing = recorded_depth_m is None or recorded_depth_m <= 0
    d_ratio = 1.0 if depth_missing else 0.0
    d_points = round(w["missing_depth"] * d_ratio, 2)

    # 6. Utility criticality
    crit_ratio = UTILITY_CRITICALITY_MAP.get(utility_type_code.lower(), 0.55)
    crit_points = round(w["utility_criticality"] * crit_ratio, 2)

    # 7. Proximity to proposed excavation
    if distance_to_excavation_m is None:
        p_ratio = 0.0
        prox_reason = "No active excavation proximity factor applied."
    elif distance_to_excavation_m <= 0.0:
        p_ratio = 1.0
        prox_reason = "Asset directly intersects a proposed excavation polygon."
    elif distance_to_excavation_m <= 5.0:
        p_ratio = 0.85
        prox_reason = f"Asset is within {distance_to_excavation_m:.1f} m of excavation boundary."
    elif distance_to_excavation_m <= 15.0:
        p_ratio = 0.55
        prox_reason = f"Asset is within {distance_to_excavation_m:.1f} m review buffer."
    elif distance_to_excavation_m <= 30.0:
        p_ratio = 0.25
        prox_reason = f"Asset is {distance_to_excavation_m:.1f} m from excavation boundary."
    else:
        p_ratio = 0.0
        prox_reason = f"Asset is {distance_to_excavation_m:.1f} m away (outside immediate buffer)."
    p_points = round(w["excavation_proximity"] * p_ratio, 2)

    total_score = round(
        min(100.0, u_points + q_points + a_points + c_points + d_points + crit_points + p_points),
        2,
    )
    category = categorize_priority(total_score)

    factors = [
        {
            "factor": "Record Uncertainty",
            "score": u_points,
            "max_weight": w["uncertainty"],
            "reason": f"Verification status is '{verification_status}'.",
        },
        {
            "factor": "Data Quality Issues",
            "score": q_points,
            "max_weight": w["quality_issues"],
            "reason": f"{open_issue_count} open issue(s)"
            + (" including Critical severity." if has_critical_issue else "."),
        },
        {
            "factor": "Record Age",
            "score": a_points,
            "max_weight": w["record_age"],
            "reason": age_reason,
        },
        {
            "factor": "Conflicting Sources",
            "score": c_points,
            "max_weight": w["conflicting_sources"],
            "reason": "Conflicting multi-source evidence present."
            if has_conflict
            else "No recorded evidence conflicts.",
        },
        {
            "factor": "Missing Depth",
            "score": d_points,
            "max_weight": w["missing_depth"],
            "reason": "Depth below ground level is missing or invalid."
            if depth_missing
            else f"Recorded depth is {recorded_depth_m:.2f} m.",
        },
        {
            "factor": "Utility Criticality",
            "score": crit_points,
            "max_weight": w["utility_criticality"],
            "reason": f"Utility category '{utility_type_code}' criticality factor {crit_ratio:.2f}.",
        },
        {
            "factor": "Excavation Proximity",
            "score": p_points,
            "max_weight": w["excavation_proximity"],
            "reason": prox_reason,
        },
    ]

    actions: list[str] = []
    if has_conflict:
        actions.append("Reconcile conflicting utility records against original CAD/as-built files.")
    if verification_status in {"Unverified", "Unknown", "Approximate"}:
        actions.append("Schedule Ground Penetrating Radar (GPR) or electromagnetic locating scan.")
    if depth_missing:
        actions.append("Confirm actual burial depth via trial pit / vacuum excavation before digging.")
    if open_issue_count > 0:
        actions.append(f"Resolve {open_issue_count} open data quality issue(s) in the Data Quality queue.")
    if distance_to_excavation_m is not None and distance_to_excavation_m <= 15.0:
        actions.append("Notify utility owner and perform mandatory hand-digging within safety corridor.")
    if not actions:
        actions.append("Maintain periodic record audit and verify before any nearby excavation permits.")

    return {
        "priority_score": total_score,
        "priority_category": category,
        "contributing_factors": factors,
        "recommended_actions": actions,
        "methodology_note": METHODOLOGY_NOTE,
    }
