"""Multi-format spatial data import service (GeoJSON, CSV Coordinates, CSV WKT).

Strictly enforces explicit CRS declaration — never silently assumes a CRS for ambiguous data.
"""

from __future__ import annotations

import csv
import io
import json
import uuid
from typing import Any

from geoalchemy2.shape import from_shape
from shapely.geometry import Point
from sqlalchemy.orm import Session

from app.core.exceptions import SpatialValidationError
from app.models.domain import ImportJob, Notification, User, UtilityAsset, UtilityType
from app.services.geo_utils import (
    check_wgs84_bounds,
    parse_geojson_geometry,
    parse_wkt_geometry,
    reproject_geometry,
    validate_crs_code,
    validate_geometry,
)

SUPPORTED_VERIFICATION = {"Verified", "Approximate", "Conflicting", "Unverified", "Unknown"}


def _safe_float(val: Any) -> float | None:
    if val is None or str(val).strip() == "":
        return None
    try:
        return float(str(val).strip())
    except ValueError:
        return None


def _safe_int(val: Any) -> int | None:
    if val is None or str(val).strip() == "":
        return None
    try:
        return int(float(str(val).strip()))
    except ValueError:
        return None


def preview_import_file(filename: str, content: bytes, file_format: str) -> dict[str, Any]:
    """Parse uploaded file and return columns, detected CRS (if any), and sample rows."""
    text_data = content.decode("utf-8-sig", errors="replace")

    if file_format == "geojson":
        try:
            payload = json.loads(text_data)
        except json.JSONDecodeError as exc:
            raise SpatialValidationError(f"Invalid GeoJSON file: {exc}")

        if payload.get("type") == "FeatureCollection":
            features = payload.get("features", [])
        elif payload.get("type") == "Feature":
            features = [payload]
        else:
            raise SpatialValidationError(
                "GeoJSON must be a FeatureCollection or Feature object."
            )

        detected_crs = None
        crs_obj = payload.get("crs")
        if isinstance(crs_obj, dict):
            props = crs_obj.get("properties") or {}
            detected_crs = props.get("name")

        columns: set[str] = set()
        sample_rows: list[dict[str, Any]] = []
        for feat in features[:10]:
            props = feat.get("properties") or {}
            columns.update(props.keys())
            sample_rows.append(
                {
                    **props,
                    "_geometry_type": (feat.get("geometry") or {}).get("type"),
                }
            )
        return {
            "filename": filename,
            "file_format": file_format,
            "total_rows": len(features),
            "columns": sorted(columns),
            "detected_crs": detected_crs,
            "sample_rows": sample_rows,
            "crs_warning": None
            if detected_crs
            else "No explicit CRS found in GeoJSON header. Please select CRS explicitly before importing.",
        }

    if file_format in {"csv_coords", "csv_wkt"}:
        reader = csv.DictReader(io.StringIO(text_data))
        rows = list(reader)
        cols = list(reader.fieldnames or [])
        if not cols:
            raise SpatialValidationError("CSV file contains no header columns.")
        return {
            "filename": filename,
            "file_format": file_format,
            "total_rows": len(rows),
            "columns": cols,
            "detected_crs": None,
            "sample_rows": rows[:10],
            "crs_warning": "CSV files do not embed CRS metadata. You must explicitly select the coordinate system before importing.",
        }

    raise SpatialValidationError(
        f"Unsupported file format '{file_format}'. Use 'geojson', 'csv_coords', or 'csv_wkt'."
    )


def execute_import(
    db: Session,
    *,
    filename: str,
    content: bytes,
    file_format: str,
    declared_crs: str | None,
    field_mapping: dict[str, str],
    default_source_id: int | None = None,
    dry_run: bool = False,
    user: User | None = None,
) -> dict[str, Any]:
    """Validate and optionally commit GeoJSON/CSV utility asset records."""
    # Never silently assume CRS!
    crs_obj = validate_crs_code(declared_crs)
    source_epsg = crs_obj.to_epsg()

    text_data = content.decode("utf-8-sig", errors="replace")
    utility_types = {ut.code.lower(): ut for ut in db.query(UtilityType).all()}
    existing_uids = {row[0] for row in db.query(UtilityAsset.asset_uid).all()}
    seen_uids: set[str] = set()

    raw_items: list[tuple[int, dict[str, Any], Any]] = []
    if file_format == "geojson":
        try:
            payload = json.loads(text_data)
        except json.JSONDecodeError as exc:
            raise SpatialValidationError(f"Invalid GeoJSON: {exc}")
        features = (
            payload.get("features", [])
            if payload.get("type") == "FeatureCollection"
            else ([payload] if payload.get("type") == "Feature" else [])
        )
        for idx, feat in enumerate(features, start=1):
            raw_items.append((idx, feat.get("properties") or {}, feat.get("geometry")))
    elif file_format in {"csv_coords", "csv_wkt"}:
        reader = csv.DictReader(io.StringIO(text_data))
        for idx, row in enumerate(reader, start=1):
            raw_items.append((idx, row, None))
    else:
        raise SpatialValidationError(f"Unsupported format '{file_format}'.")

    errors: list[dict[str, Any]] = []
    valid_assets: list[UtilityAsset] = []

    def get_mapped(props: dict[str, Any], target_field: str) -> Any:
        col = field_mapping.get(target_field)
        if not col:
            return props.get(target_field)
        return props.get(col)

    for row_num, props, geom_obj in raw_items:
        row_errors: list[str] = []
        asset_uid = str(get_mapped(props, "asset_uid") or "").strip()
        name = str(get_mapped(props, "name") or "").strip()
        util_raw = str(get_mapped(props, "utility_type") or "").strip().lower()

        if not asset_uid:
            row_errors.append("Missing required asset_uid.")
        elif asset_uid in existing_uids or asset_uid in seen_uids:
            row_errors.append(f"Duplicate asset_uid '{asset_uid}'.")

        if not name:
            row_errors.append("Missing required asset name.")

        ut = utility_types.get(util_raw)
        if not ut:
            row_errors.append(
                f"Invalid utility_type '{util_raw}'. Valid: {', '.join(sorted(utility_types.keys()))}."
            )

        shapely_geom = None
        try:
            if file_format == "geojson":
                shapely_geom = validate_geometry(parse_geojson_geometry(geom_obj))
            elif file_format == "csv_wkt":
                wkt_col = field_mapping.get("wkt") or "wkt"
                shapely_geom = validate_geometry(parse_wkt_geometry(str(props.get(wkt_col) or "")))
            elif file_format == "csv_coords":
                lon_col = field_mapping.get("lon") or "longitude"
                lat_col = field_mapping.get("lat") or "latitude"
                x = _safe_float(props.get(lon_col))
                y = _safe_float(props.get(lat_col))
                if x is None or y is None:
                    raise SpatialValidationError(
                        f"Invalid or missing coordinates ({lon_col}/{lat_col})."
                    )
                shapely_geom = validate_geometry(Point(x, y))

            # Reproject from declared CRS into WGS84 EPSG:4326 for storage
            shapely_geom = reproject_geometry(shapely_geom, crs_obj, 4326)
            if not check_wgs84_bounds(shapely_geom):
                raise SpatialValidationError(
                    "Reprojected coordinates fall outside valid WGS84 bounds (-180..180, -90..90)."
                )
        except SpatialValidationError as exc:
            row_errors.append(str(exc))

        ver_status = str(get_mapped(props, "verification_status") or "Unverified").strip().title()
        if ver_status not in SUPPORTED_VERIFICATION:
            ver_status = "Unverified"

        depth_m = _safe_float(get_mapped(props, "recorded_depth_m"))
        if depth_m is not None and (depth_m < 0 or depth_m > 50):
            row_errors.append(f"recorded_depth_m ({depth_m}) out of plausible range (0..50m).")

        diameter_mm = _safe_float(get_mapped(props, "diameter_mm"))
        if diameter_mm is not None and (diameter_mm <= 0 or diameter_mm > 10000):
            row_errors.append(f"diameter_mm ({diameter_mm}) out of valid range.")

        if row_errors:
            errors.append(
                {
                    "row": row_num,
                    "asset_uid": asset_uid or "<missing>",
                    "errors": row_errors,
                }
            )
            continue

        seen_uids.add(asset_uid)
        assert ut is not None and shapely_geom is not None

        asset = UtilityAsset(
            asset_uid=asset_uid,
            name=name,
            utility_type_id=ut.id,
            geometry=from_shape(shapely_geom, srid=4326),
            source_srid=source_epsg or 4326,
            installation_year=_safe_int(get_mapped(props, "installation_year")),
            material=str(get_mapped(props, "material") or "").strip() or None,
            diameter_mm=diameter_mm,
            recorded_depth_m=depth_m,
            condition=str(get_mapped(props, "condition") or "Unknown").strip() or "Unknown",
            source_id=default_source_id,
            source_reference=str(get_mapped(props, "source_reference") or filename).strip(),
            verification_status=ver_status,
            confidence_score=_safe_float(get_mapped(props, "confidence_score")),
            ward_zone=str(get_mapped(props, "ward_zone") or "").strip() or None,
            notes=str(get_mapped(props, "notes") or "").strip() or None,
            created_by_id=user.id if user else None,
            is_synthetic=False,
        )
        valid_assets.append(asset)

    job_uid = f"IMP-{uuid.uuid4().hex[:8].upper()}"
    if not dry_run:
        for asset in valid_assets:
            db.add(asset)
        db.add(
            ImportJob(
                job_uid=job_uid,
                filename=filename,
                file_format=file_format,
                declared_crs=str(declared_crs),
                total_rows=len(raw_items),
                imported_rows=len(valid_assets),
                rejected_rows=len(errors),
                error_summary=errors[:50],
                created_by_id=user.id if user else None,
            )
        )
        db.add(
            Notification(
                title=f"Data Import Completed: {filename}",
                message=f"{len(valid_assets)} asset(s) imported, {len(errors)} rejected (CRS: {declared_crs}).",
                category="import",
                severity="warning" if errors else "info",
                link_path="/assets",
            )
        )
        db.commit()

    return {
        "job_uid": job_uid,
        "dry_run": dry_run,
        "filename": filename,
        "declared_crs": str(declared_crs),
        "total_rows": len(raw_items),
        "imported_rows": len(valid_assets),
        "rejected_rows": len(errors),
        "errors": errors[:100],
    }
