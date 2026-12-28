"""Tests for all 9 automated Data Quality Engine rules."""

from datetime import datetime, timedelta, timezone
from shapely.geometry import LineString, Polygon

from app.services.quality_engine import evaluate_asset_record


def test_clean_record_produces_no_issues():
    clean = {
        "asset_uid": "WTR-0001",
        "name": "Clean Water Main",
        "utility_type_code": "water",
        "shapely_geom": LineString([(77.59, 12.97), (77.591, 12.971)]),
        "source_srid": 4326,
        "installation_year": 2022,
        "material": "Ductile Iron",
        "diameter_mm": 300.0,
        "recorded_depth_m": 1.4,
        "source_id": 1,
        "source_reference": "DWG-101",
        "verification_status": "Verified",
        "confidence_score": 92.0,
        "last_verified_at": datetime.now(timezone.utc) - timedelta(days=90),
    }
    assert evaluate_asset_record(clean) == []


def test_all_nine_defect_rules_detected():
    stale_date = datetime.now(timezone.utc) - timedelta(days=365 * 8)
    bad = {
        "asset_uid": "DUP-01",
        "name": "",
        "utility_type_code": "telecom",
        "shapely_geom": Polygon([(0, 0), (2, 2), (2, 0), (0, 2), (0, 0)]),  # invalid
        "source_srid": None,  # missing CRS
        "installation_year": 2099,  # inconsistent
        "material": None,  # missing mandatory
        "diameter_mm": 900.0,  # inconsistent for telecom
        "recorded_depth_m": None,  # missing mandatory
        "source_id": None,
        "source_reference": None,  # missing provenance
        "verification_status": "Verified",
        "confidence_score": 30.0,  # inconsistent with Verified
        "last_verified_at": stale_date,  # stale
    }
    issues = evaluate_asset_record(bad, duplicate_uids={"DUP-01"})
    issue_types = {i["issue_type"] for i in issues}
    assert "missing_mandatory_field" in issue_types
    assert "duplicate_asset_id" in issue_types
    assert "invalid_geometry" in issue_types
    assert "missing_crs" in issue_types
    assert "stale_record" in issue_types
    assert "missing_provenance" in issue_types
    assert "inconsistent_attributes" in issue_types

    empty_rec = dict(bad, asset_uid="EMPTY-01", shapely_geom=None, source_srid=99999)
    empty_types = {i["issue_type"] for i in evaluate_asset_record(empty_rec)}
    assert "empty_geometry" in empty_types
    assert "incorrect_crs" in empty_types
