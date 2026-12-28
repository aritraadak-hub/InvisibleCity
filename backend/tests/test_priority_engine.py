"""Tests for deterministic heuristic Inspection Priority Engine."""

from app.services.priority_engine import (
    calculate_priority_score,
    categorize_priority,
    normalize_weights,
)


def test_weights_normalize_to_100():
    w = normalize_weights({"uncertainty": 50, "quality_issues": 50})
    assert abs(sum(w.values()) - 100.0) < 0.05


def test_conflicting_intersecting_asset_scores_higher_than_verified_asset():
    verified = calculate_priority_score(
        verification_status="Verified",
        utility_type_code="stormwater",
        open_issue_count=0,
        installation_year=2024,
        recorded_depth_m=1.5,
        distance_to_excavation_m=45.0,
    )
    conflicting = calculate_priority_score(
        verification_status="Conflicting",
        utility_type_code="electricity",
        open_issue_count=3,
        has_critical_issue=True,
        installation_year=1998,
        recorded_depth_m=None,
        evidence_conflict_count=2,
        distance_to_excavation_m=0.0,
    )
    assert conflicting["priority_score"] > verified["priority_score"]
    assert conflicting["priority_category"] == "Critical"
    assert verified["priority_category"] == "Low"
    assert len(conflicting["contributing_factors"]) == 7
    assert "NOT a validated physical risk prediction" in conflicting["methodology_note"]


def test_priority_categories():
    assert categorize_priority(75) == "Critical"
    assert categorize_priority(55) == "High"
    assert categorize_priority(35) == "Medium"
    assert categorize_priority(10) == "Low"
