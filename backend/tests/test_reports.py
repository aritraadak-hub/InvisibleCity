"""Tests for PDF and CSV report generation including safety disclaimer."""

from app.core.config import settings
from app.services.report_service import _build_csv, _build_pdf


def test_csv_report_includes_headers_and_safety_warning():
    data = _build_csv(
        "Test Screening Report",
        ["Asset UID", "Distance (m)"],
        [["SYN-WTR-0001", "0.00"]],
        "PostGIS ST_Intersects",
        ["Navapur Municipal GIS"],
    )
    text = data.decode("utf-8-sig")
    assert "Asset UID" in text
    assert "SYN-WTR-0001" in text
    assert settings.SAFETY_WARNING in text


def test_pdf_report_returns_valid_pdf_bytes():
    pdf_bytes = _build_pdf(
        "Test PDF Report",
        "Synthetic Demo",
        ["Generated: 2026-12-28"],
        ["Asset UID", "Status"],
        [["SYN-WTR-0001", "Conflicting"]],
        "PostGIS ST_DWithin",
        ["Navapur GIS"],
    )
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000
