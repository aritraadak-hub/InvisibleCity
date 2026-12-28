"""Deterministic generator for InvisibleCity's fictional Indian-city synthetic dataset.

Generates JSON and GeoJSON files in data/synthetic/ containing:
- 7 data sources
- 168 underground utility assets across 6 categories
- Multi-source evidence records (including conflicting records)
- Deliberate data quality issues (missing depth, missing CRS, stale dates, etc.)
- 4 sample excavation polygons

DISCLAIMER: All locations and records are completely fictional and represent
a synthetic demonstration urban district ("Navapur Central Sector"). They do NOT
represent actual underground utilities.
"""

from __future__ import annotations

import json
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "synthetic"

# Fictional center coordinates (grid inspired by Indian urban arterial network)
CENTER_LON = 77.5946
CENTER_LAT = 12.9716

WARDS = [
    "Ward 12 — Market Corridor",
    "Ward 14 — Central Avenue",
    "Ward 18 — Civic Enclave",
    "Ward 21 — Station Precinct",
    "Ward 24 — Tech Hub East",
    "Ward 27 — Lakeview Sector",
]

CORRIDOR_NAMES = [
    "MG Arterial Road",
    "Residency Link Road",
    "Nehru Crossway",
    "Station Feeder Lane",
    "Civic Plaza Spine",
    "Bazaar Main Street",
    "Canal Boulevard",
    "Greenfield Bypass",
    "Shastri Ring Segment",
    "Vidya Marg",
    "Indira Sector Ave",
    "Old Fort Approach",
]

UTILITY_SPECS = {
    "water": {
        "prefix": "WTR",
        "count": 38,
        "materials": ["Ductile Iron", "Cast Iron", "HDPE", "MS Steel"],
        "diameters": [150, 200, 300, 450, 600],
        "depth_range": (0.9, 2.4),
        "names": ["Water Transmission Main", "Distribution Feeder", "Zonal Supply Line"],
    },
    "sewer": {
        "prefix": "SWR",
        "count": 32,
        "materials": ["RCC NP3", "Stoneware", "HDPE Corrugated", "DI Sewer"],
        "diameters": [200, 300, 450, 600, 900],
        "depth_range": (1.8, 4.2),
        "names": ["Trunk Sewer Collector", "Lateral Sewer Line", "Intercepting Drain"],
    },
    "stormwater": {
        "prefix": "STM",
        "count": 24,
        "materials": ["RCC Box", "RCC NP4", "Precast Concrete"],
        "diameters": [450, 600, 900, 1200, 1500],
        "depth_range": (1.2, 3.0),
        "names": ["Stormwater Culvert", "Roadside SWD Channel", "Monsoon Outfall Drain"],
    },
    "electricity": {
        "prefix": "ELC",
        "count": 32,
        "materials": ["XLPE 11kV Cable", "HT Armored 33kV", "LT UG Cable", "Ducted Copper"],
        "diameters": [65, 90, 110, 150, 200],
        "depth_range": (0.7, 1.8),
        "names": ["11kV HT Feeder", "33kV Ring Main", "LT Distribution Cable"],
    },
    "telecom": {
        "prefix": "TEL",
        "count": 26,
        "materials": ["HDPE OFC Duct", "PVC Multi-Duct", "Fiber Microduct"],
        "diameters": [40, 50, 90, 110],
        "depth_range": (0.5, 1.4),
        "names": ["Fiber Optic Trunk", "Metro OFC Duct", "Last-Mile Telecom Conduit"],
    },
    "other": {
        "prefix": "OTH",
        "count": 16,
        "materials": ["MDPE Gas Pipe", "Steel CGD Main", "Insulated Utility Duct"],
        "diameters": [63, 110, 160, 225],
        "depth_range": (0.8, 2.1),
        "names": ["CGD City Gas Pipe", "Utility Service Conduit", "District Cooling Line"],
    },
}

DATA_SOURCES = [
    {
        "code": "SRC-MUN-GIS",
        "name": "Navapur Municipal GIS Baseline (Synthetic)",
        "source_type": "Municipal GIS",
        "provider": "Navapur Smart City Corporation",
        "reliability_rating": "Medium",
        "crs_code": "EPSG:4326",
        "survey_date": "2024-06-15T00:00:00+00:00",
        "coverage_area": "Central & Market Wards",
        "notes": "Synthetic baseline GIS compilation combining departmental line maps.",
        "is_synthetic": True,
    },
    {
        "code": "SRC-GPR-2025",
        "name": "Corridor GPR Scan Campaign 2025 (Synthetic)",
        "source_type": "GPR Scan",
        "provider": "SubSurface GeoLabs India",
        "reliability_rating": "High",
        "crs_code": "EPSG:4326",
        "survey_date": "2025-11-10T00:00:00+00:00",
        "coverage_area": "MG Arterial & Civic Enclave",
        "notes": "Simulated high-confidence Ground Penetrating Radar survey.",
        "is_synthetic": True,
    },
    {
        "code": "SRC-ASBUILT-CAD",
        "name": "As-Built Engineering CAD Submissions (Synthetic)",
        "source_type": "As-Built Survey",
        "provider": "Urban Infrastructure Works Div.",
        "reliability_rating": "High",
        "crs_code": "EPSG:32643",
        "survey_date": "2024-02-20T00:00:00+00:00",
        "coverage_area": "Tech Hub East & Station Precinct",
        "notes": "Synthetic post-construction CAD alignments converted to WGS84.",
        "is_synthetic": True,
    },
    {
        "code": "SRC-LEGACY-MAP",
        "name": "Digitized 1998-2012 Paper Water Maps (Synthetic)",
        "source_type": "Legacy Paper Map",
        "provider": "Municipal Water Board Archives",
        "reliability_rating": "Legacy",
        "crs_code": None,
        "survey_date": "2012-08-01T00:00:00+00:00",
        "coverage_area": "Old Fort & Market Corridor",
        "notes": "Scanned legacy paper schematics lacking explicit CRS metadata.",
        "is_synthetic": True,
    },
    {
        "code": "SRC-ELEC-BOARD",
        "name": "Power Utility Underground Cable Register (Synthetic)",
        "source_type": "CAD Drawing",
        "provider": "Navapur Electricity Distribution Co.",
        "reliability_rating": "Medium",
        "crs_code": "EPSG:4326",
        "survey_date": "2023-03-18T00:00:00+00:00",
        "coverage_area": "Citywide Arterial Grid",
        "notes": "Synthetic 11kV/33kV feeder corridors; some depth fields incomplete.",
        "is_synthetic": True,
    },
    {
        "code": "SRC-TEL-PERMIT",
        "name": "Telecom Right-of-Way Permit Layer (Synthetic)",
        "source_type": "Telecom Permit",
        "provider": "Multi-Operator Fiber Consortium",
        "reliability_rating": "Low",
        "crs_code": "EPSG:4326",
        "survey_date": "2020-09-12T00:00:00+00:00",
        "coverage_area": "Central Avenue & Tech Hub East",
        "notes": "Permit corridor submissions rather than post-lay surveys.",
        "is_synthetic": True,
    },
    {
        "code": "SRC-FIELD-APP",
        "name": "Field Engineer Trial-Pit Logs (Synthetic)",
        "source_type": "Field Inspection",
        "provider": "InvisibleCity Field Cell",
        "reliability_rating": "High",
        "crs_code": "EPSG:4326",
        "survey_date": "2026-04-05T00:00:00+00:00",
        "coverage_area": "Priority Excavation Zones",
        "notes": "Synthetic field verification records from trial-pit inspections.",
        "is_synthetic": True,
    },
]


def _make_line_coords(rng: random.Random, idx: int, horizontal: bool) -> list[list[float]]:
    offset_x = ((idx % 12) - 5.5) * 0.0021 + rng.uniform(-0.0005, 0.0005)
    offset_y = ((idx % 10) - 4.5) * 0.0018 + rng.uniform(-0.0004, 0.0004)
    length = rng.uniform(0.0022, 0.0068)
    jitter = rng.uniform(-0.00018, 0.00018)

    if horizontal:
        x0 = CENTER_LON + offset_x - length / 2
        y0 = CENTER_LAT + offset_y
        x1 = CENTER_LON + offset_x
        y1 = y0 + jitter
        x2 = CENTER_LON + offset_x + length / 2
        y2 = y0 + rng.uniform(-0.00025, 0.00025)
    else:
        x0 = CENTER_LON + offset_x
        y0 = CENTER_LAT + offset_y - length / 2
        x1 = x0 + jitter
        y1 = CENTER_LAT + offset_y
        x2 = x0 + rng.uniform(-0.00025, 0.00025)
        y2 = CENTER_LAT + offset_y + length / 2

    return [[round(x0, 6), round(y0, 6)], [round(x1, 6), round(y1, 6)], [round(x2, 6), round(y2, 6)]]


def generate_dataset() -> tuple[dict, list[dict], dict, list[dict]]:
    rng = random.Random(20261228)
    now = datetime(2026, 12, 15, tzinfo=timezone.utc)
    features: list[dict] = []
    source_codes = [s["code"] for s in DATA_SOURCES]
    asset_counter = 0

    for util_code, spec in UTILITY_SPECS.items():
        for i in range(1, spec["count"] + 1):
            asset_counter += 1
            asset_uid = f"SYN-{spec['prefix']}-{i:04d}"
            horizontal = (asset_counter % 2 == 0)
            coords = _make_line_coords(rng, asset_counter, horizontal)
            ward = WARDS[asset_counter % len(WARDS)]
            corridor = CORRIDOR_NAMES[asset_counter % len(CORRIDOR_NAMES)]
            label = spec["names"][i % len(spec["names"])]

            # Assign realistic uncertainty status distribution
            roll = rng.random()
            if roll < 0.28:
                ver_status = "Verified"
                conf = round(rng.uniform(84, 98), 1)
                conf_notes = "Cross-checked with GPR scan or recent trial-pit survey."
            elif roll < 0.52:
                ver_status = "Approximate"
                conf = round(rng.uniform(55, 79), 1)
                conf_notes = "Derived from municipal GIS compilation; horizontal accuracy ±1.5–3 m."
            elif roll < 0.68:
                ver_status = "Unverified"
                conf = round(rng.uniform(30, 52), 1)
                conf_notes = "Unverified permit or contractor drawing without field confirmation."
            elif roll < 0.85:
                ver_status = "Conflicting"
                conf = round(rng.uniform(25, 58), 1)
                conf_notes = "Multiple sources disagree on horizontal offset or burial depth."
            else:
                ver_status = "Unknown"
                conf = round(rng.uniform(10, 32), 1)
                conf_notes = "Legacy record with incomplete provenance and unconfirmed alignment."

            # Pick plausible source
            if util_code == "electricity":
                src_code = rng.choice(["SRC-ELEC-BOARD", "SRC-GPR-2025", "SRC-MUN-GIS"])
            elif util_code == "telecom":
                src_code = rng.choice(["SRC-TEL-PERMIT", "SRC-MUN-GIS", "SRC-FIELD-APP"])
            elif ver_status == "Verified":
                src_code = rng.choice(["SRC-GPR-2025", "SRC-ASBUILT-CAD", "SRC-FIELD-APP"])
            elif ver_status in {"Unknown", "Conflicting"}:
                src_code = rng.choice(["SRC-LEGACY-MAP", "SRC-MUN-GIS", "SRC-TEL-PERMIT"])
            else:
                src_code = rng.choice(source_codes)

            inst_year = rng.randint(1994, 2025)
            material = rng.choice(spec["materials"])
            diameter_mm = float(rng.choice(spec["diameters"]))
            depth_m: float | None = round(rng.uniform(*spec["depth_range"]), 2)
            source_srid: int | None = 4326
            source_ref = f"DWG-{spec['prefix']}-{inst_year}-{i:03d}"
            condition = rng.choice(["Good", "Fair", "Fair", "Poor", "Unknown"])
            days_ago = rng.randint(30, 900)
            last_verified_at: str | None = (now - timedelta(days=days_ago)).isoformat()

            # Deliberately inject realistic data quality defects across ~30% of synthetic records
            if i % 9 == 0:
                depth_m = None  # Missing depth
            if i % 11 == 0:
                material = None  # Missing mandatory field
            if i % 14 == 0:
                source_srid = None  # Missing CRS
            if i % 15 == 0:
                src_code = None  # Missing provenance
                source_ref = None
            if i % 7 == 0:
                # Stale record (> 6 years old)
                stale_days = rng.randint(2200, 4200)
                last_verified_at = (now - timedelta(days=stale_days)).isoformat()
            if i == 5 and util_code == "telecom":
                diameter_mm = 900.0  # Inconsistent telecom duct diameter
            if i == 6 and util_code == "water":
                ver_status = "Verified"
                conf = 42.0  # Inconsistent Verified + low confidence score
            if i == 10 and util_code == "sewer":
                source_srid = 24378  # Unexpected/legacy CRS code

            evidence = []
            primary_obs = last_verified_at or (now - timedelta(days=365)).isoformat()
            if src_code:
                evidence.append(
                    {
                        "source_code": src_code,
                        "evidence_type": "Survey" if ver_status == "Verified" else "Record Map",
                        "status_assigned": ver_status,
                        "reported_depth_m": depth_m,
                        "reported_material": material,
                        "summary": f"Primary record sourced from {src_code} ({source_ref or 'unreferenced'}).",
                        "observed_date": primary_obs,
                    }
                )
            if ver_status == "Conflicting":
                alt_depth = round((depth_m or 1.4) + rng.choice([-0.8, 0.9, 1.3]), 2)
                alt_depth = max(0.3, alt_depth)
                evidence.append(
                    {
                        "source_code": "SRC-LEGACY-MAP",
                        "evidence_type": "Conflicting Record",
                        "status_assigned": "Conflicting",
                        "reported_depth_m": alt_depth,
                        "reported_material": spec["materials"][0],
                        "summary": (
                            f"Secondary legacy sheet reports depth {alt_depth:.2f} m vs primary "
                            f"{f'{depth_m:.2f} m' if depth_m is not None else 'missing depth'}."
                        ),
                        "observed_date": "2014-05-11T00:00:00+00:00",
                    }
                )

            features.append(
                {
                    "type": "Feature",
                    "geometry": {"type": "LineString", "coordinates": coords},
                    "properties": {
                        "asset_uid": asset_uid,
                        "name": f"{corridor} {label} #{i}",
                        "utility_type_code": util_code,
                        "source_srid": source_srid,
                        "installation_year": inst_year,
                        "material": material,
                        "diameter_mm": diameter_mm,
                        "recorded_depth_m": depth_m,
                        "condition": condition,
                        "source_code": src_code,
                        "source_reference": source_ref,
                        "verification_status": ver_status,
                        "confidence_score": conf,
                        "confidence_notes": conf_notes,
                        "ward_zone": ward,
                        "last_verified_at": last_verified_at,
                        "is_synthetic": True,
                        "notes": (
                            "SYNTHETIC DEMO RECORD — Fictional Navapur utility network; "
                            "does NOT represent real underground infrastructure."
                        ),
                        "evidence": evidence,
                    },
                }
            )

    excavation_polygons = {
        "type": "FeatureCollection",
        "name": "Navapur Synthetic Excavation Polygons",
        "features": [
            {
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[
                        [77.5932, 12.9708],
                        [77.5951, 12.9708],
                        [77.5951, 12.9721],
                        [77.5932, 12.9721],
                        [77.5932, 12.9708],
                    ]],
                },
                "properties": {
                    "name": "MG Arterial Metro Shaft Trench (Synthetic)",
                    "description": "Proposed utility relocation trench for metro ventilation shaft.",
                    "buffer_distance_m": 20.0,
                },
            },
            {
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[
                        [77.5968, 12.9726],
                        [77.5988, 12.9726],
                        [77.5988, 12.9739],
                        [77.5968, 12.9739],
                        [77.5968, 12.9726],
                    ]],
                },
                "properties": {
                    "name": "Tech Hub SWD Box Culvert Upgrade (Synthetic)",
                    "description": "Monsoon stormwater box culvert replacement excavation.",
                    "buffer_distance_m": 15.0,
                },
            },
            {
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[
                        [77.5890, 12.9685],
                        [77.5912, 12.9685],
                        [77.5912, 12.9698],
                        [77.5890, 12.9698],
                        [77.5890, 12.9685],
                    ]],
                },
                "properties": {
                    "name": "Market Ward Water Valve Chamber (Synthetic)",
                    "description": "Scheduled sluice valve replacement pit in old market sector.",
                    "buffer_distance_m": 15.0,
                },
            },
            {
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[
                        [77.6005, 12.9690],
                        [77.6020, 12.9690],
                        [77.6020, 12.9702],
                        [77.6005, 12.9702],
                        [77.6005, 12.9690],
                    ]],
                },
                "properties": {
                    "name": "Lakeview Fiber Micro-Trench (Synthetic)",
                    "description": "Proposed fiber optic duct crossing along eastern sector.",
                    "buffer_distance_m": 12.0,
                },
            },
        ],
    }

    geojson_assets = {
        "type": "FeatureCollection",
        "name": "Navapur Synthetic Utility Assets (Fictional Demo Data)",
        "features": features,
    }

    sample_tasks_meta = [
        {
            "task_index": i + 1,
            "note": "Seeded inspection task template linked dynamically to top-priority synthetic assets.",
        }
        for i in range(18)
    ]

    return geojson_assets, DATA_SOURCES, excavation_polygons, sample_tasks_meta


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    assets_fc, sources, excavations_fc, tasks_meta = generate_dataset()

    (DATA_DIR / "utility_assets.geojson").write_text(
        json.dumps(assets_fc, indent=2), encoding="utf-8"
    )
    (DATA_DIR / "data_sources.json").write_text(
        json.dumps(sources, indent=2), encoding="utf-8"
    )
    (DATA_DIR / "excavation_polygons.geojson").write_text(
        json.dumps(excavations_fc, indent=2), encoding="utf-8"
    )
    (DATA_DIR / "inspection_tasks.json").write_text(
        json.dumps(tasks_meta, indent=2), encoding="utf-8"
    )
    print(
        f"Generated {len(assets_fc['features'])} synthetic utility assets, "
        f"{len(sources)} data sources, and {len(excavations_fc['features'])} "
        f"excavation polygons in {DATA_DIR}"
    )


if __name__ == "__main__":
    main()
