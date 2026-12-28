"""Tests for Shapely/PyProj geometry validation, CRS enforcement, and metric calculations."""

import pytest
from shapely.geometry import LineString, Polygon

from app.core.exceptions import SpatialValidationError
from app.services.geo_utils import (
    check_wgs84_bounds,
    compute_metric_area_sqm,
    compute_metric_distance_m,
    compute_metric_length_m,
    parse_geojson_geometry,
    parse_wkt_geometry,
    reproject_geometry,
    validate_crs_code,
    validate_geometry,
)
from app.services.import_service import execute_import, preview_import_file


def test_validate_crs_refuses_missing_or_invalid():
    with pytest.raises(SpatialValidationError):
        validate_crs_code(None)
    with pytest.raises(SpatialValidationError):
        validate_crs_code("")
    with pytest.raises(SpatialValidationError):
        validate_crs_code("EPSG:99999999")
    crs = validate_crs_code("EPSG:4326")
    assert crs.to_epsg() == 4326


def test_geometry_validation_rejects_empty_and_self_intersecting():
    empty_line = LineString()
    with pytest.raises(SpatialValidationError, match="empty"):
        validate_geometry(empty_line)

    bowtie = Polygon([(0, 0), (2, 2), (2, 0), (0, 2), (0, 0)])
    with pytest.raises(SpatialValidationError, match="Invalid geometry"):
        validate_geometry(bowtie, require_polygon=True)


def test_parse_geojson_and_metric_calculations():
    line_gj = {
        "type": "LineString",
        "coordinates": [[77.5940, 12.9716], [77.5950, 12.9716]],
    }
    geom = validate_geometry(parse_geojson_geometry(line_gj))
    assert check_wgs84_bounds(geom) is True
    length_m = compute_metric_length_m(geom)
    # ~0.001 deg lon at ~13 deg lat is roughly ~108 m
    assert 100.0 <= length_m <= 118.0

    poly = Polygon([
        (77.5940, 12.9710),
        (77.5950, 12.9710),
        (77.5950, 12.9720),
        (77.5940, 12.9720),
        (77.5940, 12.9710),
    ])
    area = compute_metric_area_sqm(poly)
    assert 11_000.0 <= area <= 13_000.0

    # Distance from intersecting line is 0; nearby line is > 0
    assert compute_metric_distance_m(geom, poly) == 0.0
    far_line = LineString([(77.5940, 12.9721), (77.5950, 12.9721)])
    dist = compute_metric_distance_m(far_line, poly)
    assert 8.0 <= dist <= 15.0


def test_reproject_utm_to_wgs84():
    utm_geom = reproject_geometry(LineString([(77.5946, 12.9716), (77.5956, 12.9716)]), 4326, 32643)
    roundtrip = reproject_geometry(utm_geom, 32643, 4326)
    assert abs(roundtrip.coords[0][0] - 77.5946) < 1e-5
    assert abs(roundtrip.coords[0][1] - 12.9716) < 1e-5


def test_parse_wkt_and_import_preview():
    pt = parse_wkt_geometry("POINT (77.5946 12.9716)")
    assert pt.geom_type == "Point"

    csv_bytes = b"asset_uid,name,utility_type,longitude,latitude\nT-1,Pipe A,water,77.59,12.97\n"
    prev = preview_import_file("test.csv", csv_bytes, "csv_coords")
    assert prev["total_rows"] == 1
    assert prev["detected_crs"] is None
    assert prev["crs_warning"] is not None

    with pytest.raises(SpatialValidationError, match="explicitly specified"):
        execute_import(
            db=None,  # type: ignore[arg-type]
            filename="test.csv",
            content=csv_bytes,
            file_format="csv_coords",
            declared_crs="",
            field_mapping={},
            dry_run=True,
        )
