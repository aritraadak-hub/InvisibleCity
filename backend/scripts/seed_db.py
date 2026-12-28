"""Idempotent database seed script for InvisibleCity (Render PostgreSQL + PostGIS).

Run from backend/ after Alembic migrations:
    py scripts/seed_db.py

Safe to run multiple times without creating duplicate records.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from geoalchemy2.shape import from_shape
from shapely.geometry import shape

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent
DATA_DIR = REPO_DIR / "data" / "synthetic"

sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.core.security import ROLE_PERMISSIONS, hash_password
from app.database.session import check_database_health, get_session_factory
from app.models.domain import (
    AssetEvidence,
    AuditEvent,
    DataQualityIssue,
    DataSource,
    ExcavationAssessment,
    InspectionTask,
    Notification,
    Role,
    ScoringConfig,
    User,
    UtilityAsset,
    UtilityType,
)
from app.services.excavation_service import run_excavation_assessment
from app.services.priority_engine import DEFAULT_SCORING_WEIGHTS, calculate_priority_score
from app.services.quality_engine import run_quality_scan
from scripts.generate_synthetic_data import main as generate_synthetic_files

UTILITY_TYPES_SEED = [
    ("water", "Water", "#06b6d4", 0.85, "Potable and raw water transmission/distribution mains."),
    ("sewer", "Sewer", "#a855f7", 0.70, "Sanitary sewer trunk and lateral collection lines."),
    ("stormwater", "Stormwater", "#3b82f6", 0.55, "Stormwater box culverts and drainage channels."),
    ("electricity", "Electricity", "#f59e0b", 1.00, "Underground HT/LT power cables and feeders."),
    ("telecom", "Telecommunications", "#10b981", 0.65, "Fiber optic trunks and multi-duct conduits."),
    ("other", "Other Utilities", "#94a3b8", 0.50, "City gas distribution and auxiliary utility ducts."),
]

ROLE_DESCRIPTIONS = {
    "Administrator": "Full platform governance, RBAC, scoring weights, and asset deletion.",
    "Engineer": "Create/edit utility assets, run excavation screening, manage inspections & reports.",
    "Data Analyst": "Manage data imports, execute quality scans, resolve issues, and generate reports.",
    "Viewer": "Read-only access to dashboards, GIS maps, assessments, and reports.",
}


def parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def seed() -> None:
    health = check_database_health()
    if not health["database_connected"]:
        print(f"[ERROR] {health['message']}")
        sys.exit(1)
    if not health["postgis_available"]:
        print("[ERROR] PostGIS is not enabled. Run 'alembic upgrade head' first.")
        sys.exit(1)

    if not (DATA_DIR / "utility_assets.geojson").exists():
        generate_synthetic_files()

    assets_fc = json.loads((DATA_DIR / "utility_assets.geojson").read_text(encoding="utf-8"))
    sources_data = json.loads((DATA_DIR / "data_sources.json").read_text(encoding="utf-8"))
    excavations_fc = json.loads(
        (DATA_DIR / "excavation_polygons.geojson").read_text(encoding="utf-8")
    )

    SessionFactory = get_session_factory()
    db = SessionFactory()
    try:
        # 1. Roles
        roles_map: dict[str, Role] = {}
        for role_name, perms in ROLE_PERMISSIONS.items():
            role = db.query(Role).filter(Role.name == role_name).first()
            if not role:
                role = Role(
                    name=role_name,
                    description=ROLE_DESCRIPTIONS.get(role_name, ""),
                    permissions=sorted(perms),
                )
                db.add(role)
                db.flush()
            else:
                role.permissions = sorted(perms)
            roles_map[role_name] = role

        # 2. Demo users (dev password configurable via DEMO_USER_PASSWORD env var)
        if settings.is_production and not os.getenv("DEMO_USER_PASSWORD"):
            print("[INFO] Skipping demo users in production without DEMO_USER_PASSWORD env var.")
        else:
            demo_password = os.getenv("DEMO_USER_PASSWORD", "InvisibleCity!2026")
            demo_users = [
                ("admin@invisiblecity.demo", "Aarav Mehta", "Administrator", "Navapur Urban Cell"),
                ("engineer@invisiblecity.demo", "Priya Nair", "Engineer", "Excavation Screening Division"),
                ("analyst@invisiblecity.demo", "Rohan Kulkarni", "Data Analyst", "GIS Quality Lab"),
                ("viewer@invisiblecity.demo", "Ananya Rao", "Viewer", "Municipal Planning Office"),
            ]
            for email, full_name, role_name, org in demo_users:
                user = db.query(User).filter(User.email == email).first()
                if not user:
                    db.add(
                        User(
                            email=email,
                            full_name=full_name,
                            hashed_password=hash_password(demo_password),
                            role_id=roles_map[role_name].id,
                            organization=org,
                            is_active=True,
                        )
                    )
            db.flush()

        # 3. Utility types
        ut_map: dict[str, UtilityType] = {}
        for code, name, color, weight, desc in UTILITY_TYPES_SEED:
            ut = db.query(UtilityType).filter(UtilityType.code == code).first()
            if not ut:
                ut = UtilityType(
                    code=code,
                    name=name,
                    color=color,
                    criticality_weight=weight,
                    description=desc,
                )
                db.add(ut)
                db.flush()
            ut_map[code] = ut

        # 4. Scoring configuration
        if not db.query(ScoringConfig).filter(ScoringConfig.name == "default").first():
            db.add(
                ScoringConfig(
                    name="default",
                    weights=DEFAULT_SCORING_WEIGHTS,
                    stale_threshold_years=5,
                    is_active=True,
                )
            )

        # 5. Data sources
        src_map: dict[str, DataSource] = {}
        for item in sources_data:
            src = db.query(DataSource).filter(DataSource.code == item["code"]).first()
            if not src:
                src = DataSource(
                    code=item["code"],
                    name=item["name"],
                    source_type=item["source_type"],
                    provider=item["provider"],
                    reliability_rating=item["reliability_rating"],
                    crs_code=item.get("crs_code"),
                    survey_date=parse_dt(item.get("survey_date")),
                    coverage_area=item["coverage_area"],
                    notes=item.get("notes"),
                    is_synthetic=True,
                )
                db.add(src)
                db.flush()
            src_map[src.code] = src

        # 6. Utility assets & evidence
        created_assets = 0
        for feat in assets_fc["features"]:
            props = feat["properties"]
            uid = props["asset_uid"]
            existing = db.query(UtilityAsset).filter(UtilityAsset.asset_uid == uid).first()
            if existing:
                continue

            geom = shape(feat["geometry"])
            src_code = props.get("source_code")
            src_obj = src_map.get(src_code) if src_code else None
            ut_obj = ut_map[props["utility_type_code"]]

            asset = UtilityAsset(
                asset_uid=uid,
                name=props["name"],
                utility_type_id=ut_obj.id,
                geometry=from_shape(geom, srid=4326),
                source_srid=props.get("source_srid"),
                installation_year=props.get("installation_year"),
                material=props.get("material"),
                diameter_mm=props.get("diameter_mm"),
                recorded_depth_m=props.get("recorded_depth_m"),
                condition=props.get("condition", "Unknown"),
                source_id=src_obj.id if src_obj else None,
                source_reference=props.get("source_reference"),
                verification_status=props["verification_status"],
                confidence_score=props.get("confidence_score"),
                confidence_notes=props.get("confidence_notes"),
                ward_zone=props.get("ward_zone"),
                is_synthetic=True,
                notes=props.get("notes"),
                last_verified_at=parse_dt(props.get("last_verified_at")),
            )
            db.add(asset)
            db.flush()

            for ev in props.get("evidence", []):
                ev_src = src_map.get(ev.get("source_code"))
                db.add(
                    AssetEvidence(
                        asset_id=asset.id,
                        source_id=ev_src.id if ev_src else None,
                        evidence_type=ev["evidence_type"],
                        status_assigned=ev["status_assigned"],
                        reported_depth_m=ev.get("reported_depth_m"),
                        reported_material=ev.get("reported_material"),
                        summary=ev["summary"],
                        observed_date=parse_dt(ev.get("observed_date")),
                    )
                )
            created_assets += 1

        db.commit()

        # 7. Automated Data Quality Scan (idempotent via deterministic issue_uid)
        scan_result = run_quality_scan(db)

        # 8. Seed sample excavation assessments via PostGIS engine (idempotent by name)
        admin_user = db.query(User).filter(User.email == "admin@invisiblecity.demo").first()
        created_assessments = 0
        for feat in excavations_fc["features"]:
            props = feat["properties"]
            if (
                db.query(ExcavationAssessment)
                .filter(ExcavationAssessment.name == props["name"])
                .first()
            ):
                continue
            run_excavation_assessment(
                db,
                name=props["name"],
                description=props.get("description"),
                polygon_geojson=feat["geometry"],
                buffer_distance_m=float(props.get("buffer_distance_m", 15.0)),
                user=admin_user,
                is_synthetic=True,
            )
            created_assessments += 1

        # 9. Seed inspection tasks from top-priority assets (idempotent by task_uid)
        existing_tasks = db.query(InspectionTask).count()
        created_tasks = 0
        if existing_tasks == 0:
            all_assets = db.query(UtilityAsset).all()
            scored = []
            for a in all_assets:
                open_issues = sum(
                    1 for i in a.quality_issues if i.resolution_status in {"Open", "In Review"}
                )
                has_crit = any(
                    i.severity == "Critical" and i.resolution_status in {"Open", "In Review"}
                    for i in a.quality_issues
                )
                conflicts = sum(
                    1 for e in a.evidence_records if e.status_assigned == "Conflicting"
                )
                res = calculate_priority_score(
                    verification_status=a.verification_status,
                    utility_type_code=a.utility_type.code,
                    open_issue_count=open_issues,
                    has_critical_issue=has_crit,
                    installation_year=a.installation_year,
                    recorded_depth_m=a.recorded_depth_m,
                    evidence_conflict_count=conflicts,
                )
                scored.append((res["priority_score"], a, res))
            scored.sort(key=lambda x: x[0], reverse=True)

            engineer = db.query(User).filter(User.email == "engineer@invisiblecity.demo").first()
            for idx, (score, asset, res) in enumerate(scored[:18], start=1):
                task_uid = f"INS-SYN-{idx:03d}"
                if db.query(InspectionTask).filter(InspectionTask.task_uid == task_uid).first():
                    continue
                db.add(
                    InspectionTask(
                        task_uid=task_uid,
                        title=f"Verify {asset.asset_uid} ({asset.utility_type.name})",
                        asset_id=asset.id,
                        priority_score=score,
                        priority_category=res["priority_category"],
                        contributing_factors=res["contributing_factors"],
                        recommended_actions=res["recommended_actions"],
                        status="Assigned" if idx <= 6 else "Pending",
                        assigned_to_id=engineer.id if (engineer and idx <= 6) else None,
                        due_date=datetime.now(timezone.utc) + timedelta(days=7 + idx * 2),
                        is_synthetic=True,
                    )
                )
                created_tasks += 1

        # 10. Seed initial system notification & audit event once
        if db.query(Notification).count() == 0:
            db.add(
                Notification(
                    title="Synthetic Demo Dataset Active",
                    message=(
                        "Navapur fictional urban utility network loaded for demonstration. "
                        "Do not treat synthetic records as real buried infrastructure."
                    ),
                    category="system",
                    severity="info",
                    link_path="/map",
                )
            )
            db.add(
                Notification(
                    title="Data Quality Audit Complete",
                    message=(
                        f"{scan_result['issues_detected']} validation issue(s) flagged across "
                        f"{scan_result['assets_scanned']} records."
                    ),
                    category="quality",
                    severity="warning",
                    link_path="/data-quality",
                )
            )

        if db.query(AuditEvent).count() == 0:
            db.add(
                AuditEvent(
                    user_id=admin_user.id if admin_user else None,
                    user_email="system",
                    action="data_imported",
                    entity_type="synthetic_seed",
                    entity_id="navapur-v1",
                    details={
                        "assets_created": created_assets,
                        "quality_issues_detected": scan_result["issues_detected"],
                        "assessments_created": created_assessments,
                    },
                )
            )

        db.commit()
        print(
            f"[OK] Seed complete: +{created_assets} assets, "
            f"{scan_result['issues_detected']} quality issues detected "
            f"(+{scan_result['new_issues_created']} new), "
            f"+{created_assessments} assessments, +{created_tasks} inspection tasks."
        )
        print("[INFO] Total assets in DB:", db.query(UtilityAsset).count())
        if not settings.is_production:
            print("[INFO] Local demo accounts created (default password from DEMO_USER_PASSWORD or 'InvisibleCity!2026'):")
            print("       - admin@invisiblecity.demo (Administrator)")
            print("       - engineer@invisiblecity.demo (Engineer)")
            print("       - analyst@invisiblecity.demo (Data Analyst)")
            print("       - viewer@invisiblecity.demo (Viewer)")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
