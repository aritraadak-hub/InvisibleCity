"""Geospatial validation, CRS transformation, and Shapely/PyProj helpers."""

from __future__ import annotations

from typing import Any

from pyproj import CRS, Transformer
from shapely import wkt
from shapely.geometry import Polygon, mapping, shape
from shapely.geometry.base import BaseGeometry
from shapely.ops import transform

from app.core.config import settings
from app.core.exceptions import SpatialValidationError

SUPPORTED_GEOMETRY_TYPES = {
    "Point",
    "MultiPoint",
    "LineString",
    "MultiLineString",
    "Polygon",
    "MultiPolygon",
}


def validate_crs_code(crs_code: str | None) -> CRS:
    """Validate an EPSG / WKT CRS string explicitly without silent fallback."""
    if not crs_code or not str(crs_code).strip():
        raise SpatialValidationError(
            "Coordinate reference system (CRS) must be explicitly specified (e.g., EPSG:4326 or EPSG:32643)."
        )
    try:
        return CRS.from_user_input(str(crs_code).strip())
    except Exception as exc:
        raise SpatialValidationError(f"Invalid coordinate reference system '{crs_code}': {exc}")


def parse_geojson_geometry(geojson_obj: dict[str, Any] | None) -> BaseGeometry:
    """Parse a GeoJSON Geometry or Feature into a Shapely geometry."""
    if not geojson_obj or not isinstance(geojson_obj, dict):
        raise SpatialValidationError("Geometry GeoJSON object is required.")

    obj_type = geojson_obj.get("type")
    if obj_type == "Feature":
        geom_dict = geojson_obj.get("geometry")
        if not geom_dict:
            raise SpatialValidationError("GeoJSON Feature has a null geometry.")
    else:
        geom_dict = geojson_obj

    if geom_dict.get("type") not in SUPPORTED_GEOMETRY_TYPES:
        raise SpatialValidationError(
            f"Unsupported geometry type '{geom_dict.get('type')}'. Supported: {sorted(SUPPORTED_GEOMETRY_TYPES)}"
        )

    try:
        geom = shape(geom_dict)
    except Exception as exc:
        raise SpatialValidationError(f"Failed to parse GeoJSON geometry: {exc}")

    return geom


def validate_geometry(geom: BaseGeometry | None, require_polygon: bool = False) -> BaseGeometry:
    """Validate non-null, non-empty, topologically valid geometry."""
    if geom is None:
        raise SpatialValidationError("Geometry is missing.")
    if geom.is_empty:
        raise SpatialValidationError("Geometry is empty.")
    if not geom.is_valid:
        from shapely.validation import explain_validity

        reason = explain_validity(geom)
        raise SpatialValidationError(f"Invalid geometry: {reason}")
    if require_polygon and not isinstance(geom, Polygon):
        raise SpatialValidationError(
            f"Expected a Polygon geometry for excavation boundary, got {geom.geom_type}."
        )
    return geom


def check_wgs84_bounds(geom: BaseGeometry) -> bool:
    """Verify geometry coordinates fall within valid WGS84 lon/lat range."""
    minx, miny, maxx, maxy = geom.bounds
    return -180.0 <= minx <= 180.0 and -180.0 <= maxx <= 180.0 and -90.0 <= miny <= 90.0 and -90.0 <= maxy <= 90.0


def reproject_geometry(
    geom: BaseGeometry, source_crs: str | int | CRS, target_crs: str | int | CRS = 4326
) -> BaseGeometry:
    """Reproject a Shapely geometry from source_crs to target_crs."""
    src = CRS.from_epsg(source_crs) if isinstance(source_crs, int) else (
        source_crs if isinstance(source_crs, CRS) else validate_crs_code(source_crs)
    )
    dst = CRS.from_epsg(target_crs) if isinstance(target_crs, int) else (
        target_crs if isinstance(target_crs, CRS) else validate_crs_code(target_crs)
    )
    if src == dst:
        return geom
    transformer = Transformer.from_crs(src, dst, always_xy=True)
    return transform(transformer.transform, geom)


def compute_metric_length_m(geom: BaseGeometry, metric_srid: int | None = None) -> float:
    """Compute length of linear geometry in meters using projected CRS."""
    if geom is None or geom.is_empty:
        return 0.0
    target_srid = metric_srid or settings.METRIC_SRID
    projected = reproject_geometry(geom, 4326, target_srid)
    return round(float(projected.length), 2)


def compute_metric_area_sqm(geom: BaseGeometry, metric_srid: int | None = None) -> float:
    """Compute area of polygon geometry in square meters using projected CRS."""
    if geom is None or geom.is_empty:
        return 0.0
    target_srid = metric_srid or settings.METRIC_SRID
    projected = reproject_geometry(geom, 4326, target_srid)
    return round(float(projected.area), 2)


def compute_metric_distance_m(
    geom_a: BaseGeometry, geom_b: BaseGeometry, metric_srid: int | None = None
) -> float:
    """Compute shortest planar distance in meters in metric CRS."""
    target_srid = metric_srid or settings.METRIC_SRID
    proj_a = reproject_geometry(geom_a, 4326, target_srid)
    proj_b = reproject_geometry(geom_b, 4326, target_srid)
    return round(float(proj_a.distance(proj_b)), 2)


def geometry_to_geojson(geom: BaseGeometry | None) -> dict[str, Any] | None:
    if geom is None or geom.is_empty:
        return None
    return dict(mapping(geom))


def parse_wkt_geometry(wkt_text: str) -> BaseGeometry:
    if not wkt_text or not wkt_text.strip():
        raise SpatialValidationError("Empty WKT geometry string.")
    try:
        return wkt.loads(wkt_text.strip())
    except Exception as exc:
        raise SpatialValidationError(f"Invalid WKT geometry: {exc}")
