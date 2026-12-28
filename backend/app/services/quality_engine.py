"""Automated Data Quality Validation Engine.

Checks:
1. Missing mandatory fields
2. Duplicate asset IDs
3. Invalid geometries
4. Empty geometries
5. Missing coordinate reference systems (CRS)
6. Incorrect coordinate systems (CRS mismatch / out-of-bounds)
7. Stale records
8. Missing source provenance
9. Inconsistent attributes
"""

from __future__ import annotations

import hashlib
from collections import Counter
from datetime import datetime, timezone
from typing import Any

from geoalchemy2.shape import to_shape
from shapely.validation import explain_validity
from sqlalchemy.orm import Session

from app.models.domain import DataQualityIssue, DataSource, ScoringConfig, UtilityAsset


def _make_issue_uid(asset_uid: str, issue_type: str) -> str:
    digest = hashlib.sha1(f"{asset_uid}:{issue_type}".encode("utf-8")).hexdigest()[:10].upper()
    return f"DQI-{digest}"


def evaluate_asset_record(
    record: dict[str, Any],
    *,
    duplicate_uids: set[str] | None = None,
    stale_threshold_years: int = 5,
    reference_year: int | None = None,
) -> list[dict[str, str]]:
    """Pure validation function that inspects a single asset record dictionary.

    Returns a list of issue dicts with keys:
    issue_type, severity, explanation, recommended_action.
    """
    issues: list[dict[str, str]] = []
    current_year = reference_year or datetime.now(timezone.utc).year
    asset_uid = str(record.get("asset_uid") or "").strip()

    # 1. Missing mandatory fields
    missing_fields: list[str] = []
    if not asset_uid:
        missing_fields.append("asset_uid")
    if not str(record.get("name") or "").strip():
        missing_fields.append("name")
    if not str(record.get("utility_type_code") or "").strip():
        missing_fields.append("utility_type")
    if record.get("recorded_depth_m") is None:
        missing_fields.append("recorded_depth_m")
    if not str(record.get("material") or "").strip():
        missing_fields.append("material")
    if missing_fields:
        severity = "High" if any(f in {"asset_uid", "name", "utility_type"} for f in missing_fields) else "Medium"
        issues.append(
            {
                "issue_type": "missing_mandatory_field",
                "severity": severity,
                "explanation": f"Missing required metadata field(s): {', '.join(missing_fields)}.",
                "recommended_action": "Populate missing mandatory attributes from municipal as-built records or field verification.",
            }
        )

    # 2. Duplicate asset IDs
    if duplicate_uids and asset_uid and asset_uid in duplicate_uids:
        issues.append(
            {
                "issue_type": "duplicate_asset_id",
                "severity": "Critical",
                "explanation": f"Duplicate asset identifier '{asset_uid}' detected across dataset.",
                "recommended_action": "Deduplicate records and assign a canonical unique asset ID before excavation screening.",
            }
        )

    # 3 & 4. Invalid / Empty geometries
    geom = record.get("shapely_geom")
    if geom is None:
        issues.append(
            {
                "issue_type": "empty_geometry",
                "severity": "Critical",
                "explanation": "Asset record contains no spatial geometry.",
                "recommended_action": "Digitize geometry from verified survey drawings or remove non-spatial placeholder record.",
            }
        )
    else:
        if geom.is_empty:
            issues.append(
                {
                    "issue_type": "empty_geometry",
                    "severity": "Critical",
                    "explanation": "Asset geometry object is empty (0 coordinates).",
                    "recommended_action": "Replace empty geometry with valid surveyed coordinates.",
                }
            )
        elif not geom.is_valid:
            reason = explain_validity(geom)
            issues.append(
                {
                    "issue_type": "invalid_geometry",
                    "severity": "Critical",
                    "explanation": f"Topological geometry error: {reason}.",
                    "recommended_action": "Repair self-intersections or malformed vertices in GIS editor before spatial analysis.",
                }
            )

    # 5. Missing CRS
    source_srid = record.get("source_srid")
    if source_srid is None:
        issues.append(
            {
                "issue_type": "missing_crs",
                "severity": "High",
                "explanation": "Source coordinate reference system (CRS/EPSG) is not documented.",
                "recommended_action": "Verify the originating projection with the data provider and record the explicit EPSG code.",
            }
        )
    else:
        # 6. Incorrect CRS (declared non-WGS84 or coordinates outside WGS84 bounds)
        expected_epsg = {4326, 32643, 32644, 32642, 32645, 7755}
        if source_srid not in expected_epsg:
            issues.append(
                {
                    "issue_type": "incorrect_crs",
                    "severity": "High",
                    "explanation": f"Unexpected or unsupported CRS EPSG:{source_srid} recorded for asset.",
                    "recommended_action": "Reproject geometry explicitly from its native datum into EPSG:4326 (storage) and validate alignment.",
                }
            )
        elif geom is not None and not geom.is_empty:
            minx, miny, maxx, maxy = geom.bounds
            if not (-180 <= minx <= 180 and -180 <= maxx <= 180 and -90 <= miny <= 90 and -90 <= maxy <= 90):
                issues.append(
                    {
                        "issue_type": "incorrect_crs",
                        "severity": "Critical",
                        "explanation": "Stored coordinates fall outside valid WGS84 latitude/longitude bounds (-180..180, -90..90).",
                        "recommended_action": "Verify source CRS (possibly projected meters stored as lon/lat) and reproject properly.",
                    }
                )

    # 7. Stale records
    last_verified_at = record.get("last_verified_at")
    updated_at = record.get("updated_at")
    ref_dt = last_verified_at or updated_at
    if ref_dt is None:
        issues.append(
            {
                "issue_type": "stale_record",
                "severity": "Medium",
                "explanation": "No verification or update timestamp recorded; record currency cannot be established.",
                "recommended_action": "Audit record currency and record a recent verification date.",
            }
        )
    else:
        if ref_dt.tzinfo is None:
            ref_dt = ref_dt.replace(tzinfo=timezone.utc)
        age_years = (datetime.now(timezone.utc) - ref_dt).days / 365.25
        if age_years >= stale_threshold_years:
            issues.append(
                {
                    "issue_type": "stale_record",
                    "severity": "Medium" if age_years < stale_threshold_years * 2 else "High",
                    "explanation": f"Record has not been verified for approximately {age_years:.1f} years (threshold: {stale_threshold_years} yrs).",
                    "recommended_action": "Re-verify asset location and condition against current field surveys or recent permits.",
                }
            )

    # 8. Missing source provenance
    if not record.get("source_id") and not str(record.get("source_reference") or "").strip():
        issues.append(
            {
                "issue_type": "missing_provenance",
                "severity": "High",
                "explanation": "Neither a registered data source nor a source reference document is linked.",
                "recommended_action": "Link the asset to a registered Data Source and attach drawing/survey reference ID.",
            }
        )

    # 9. Inconsistent attributes
    inconsistencies: list[str] = []
    diameter_mm = record.get("diameter_mm")
    depth_m = record.get("recorded_depth_m")
    inst_year = record.get("installation_year")
    ver_status = record.get("verification_status")
    conf_score = record.get("confidence_score")
    util_code = str(record.get("utility_type_code") or "").lower()

    if depth_m is not None and (depth_m < 0 or depth_m > 25):
        inconsistencies.append(f"implausible recorded depth ({depth_m} m)")
    if diameter_mm is not None and (diameter_mm <= 0 or diameter_mm > 5000):
        inconsistencies.append(f"implausible diameter ({diameter_mm} mm)")
    if inst_year is not None and (inst_year < 1900 or inst_year > current_year):
        inconsistencies.append(f"installation year ({inst_year}) outside valid historical range")
    if ver_status == "Verified" and conf_score is not None and conf_score < 60:
        inconsistencies.append(f"marked 'Verified' but confidence score is only {conf_score:.0f}%")
    if ver_status == "Conflicting" and conf_score is not None and conf_score > 75:
        inconsistencies.append(f"marked 'Conflicting' yet confidence score is unusually high ({conf_score:.0f}%)")
    if util_code == "telecom" and diameter_mm is not None and diameter_mm > 600:
        inconsistencies.append(f"telecom conduit diameter ({diameter_mm} mm) unusually large")

    if inconsistencies:
        issues.append(
            {
                "issue_type": "inconsistent_attributes",
                "severity": "Medium",
                "explanation": "Attribute consistency warning: " + "; ".join(inconsistencies) + ".",
                "recommended_action": "Cross-check technical specifications with utility owner engineering schedules.",
            }
        )

    return issues


def run_quality_scan(db: Session) -> dict[str, Any]:
    """Run automated data quality validation across all UtilityAsset rows in PostgreSQL."""
    config = db.query(ScoringConfig).filter(ScoringConfig.is_active.is_(True)).first()
    stale_years = config.stale_threshold_years if config else 5

    assets = db.query(UtilityAsset).all()
    uid_counts = Counter(a.asset_uid for a in assets)
    duplicate_uids = {uid for uid, cnt in uid_counts.items() if cnt > 1}

    existing_issues = {
        issue.issue_uid: issue for issue in db.query(DataQualityIssue).all()
    }

    new_created = 0
    total_detected = 0
    existing_open = 0
    by_type: dict[str, int] = {}
    by_severity: dict[str, int] = {}

    for asset in assets:
        shapely_geom = None
        if asset.geometry is not None:
            try:
                shapely_geom = to_shape(asset.geometry)
            except Exception:
                shapely_geom = None

        rec = {
            "asset_uid": asset.asset_uid,
            "name": asset.name,
            "utility_type_code": asset.utility_type.code if asset.utility_type else "",
            "shapely_geom": shapely_geom,
            "source_srid": asset.source_srid,
            "installation_year": asset.installation_year,
            "material": asset.material,
            "diameter_mm": asset.diameter_mm,
            "recorded_depth_m": asset.recorded_depth_m,
            "source_id": asset.source_id,
            "source_reference": asset.source_reference,
            "verification_status": asset.verification_status,
            "confidence_score": asset.confidence_score,
            "last_verified_at": asset.last_verified_at,
            "updated_at": asset.updated_at,
        }

        detected = evaluate_asset_record(
            rec,
            duplicate_uids=duplicate_uids,
            stale_threshold_years=stale_years,
        )

        for item in detected:
            total_detected += 1
            by_type[item["issue_type"]] = by_type.get(item["issue_type"], 0) + 1
            by_severity[item["severity"]] = by_severity.get(item["severity"], 0) + 1

            issue_uid = _make_issue_uid(asset.asset_uid, item["issue_type"])
            existing = existing_issues.get(issue_uid)
            if existing:
                if existing.resolution_status in {"Open", "In Review"}:
                    existing.explanation = item["explanation"]
                    existing.severity = item["severity"]
                    existing_open += 1
            else:
                new_issue = DataQualityIssue(
                    issue_uid=issue_uid,
                    asset_id=asset.id,
                    asset_uid_ref=asset.asset_uid,
                    issue_type=item["issue_type"],
                    severity=item["severity"],
                    explanation=item["explanation"],
                    recommended_action=item["recommended_action"],
                    resolution_status="Open",
                )
                db.add(new_issue)
                existing_issues[issue_uid] = new_issue
                new_created += 1

    db.commit()
    return {
        "assets_scanned": len(assets),
        "issues_detected": total_detected,
        "new_issues_created": new_created,
        "existing_open_issues": existing_open,
        "by_type": by_type,
        "by_severity": by_severity,
    }
