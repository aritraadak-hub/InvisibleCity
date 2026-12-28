"""PDF (ReportLab) and CSV report generation service."""

from __future__ import annotations

import csv
import io
import uuid
from datetime import datetime, timezone
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.domain import (
    DataQualityIssue,
    DataSource,
    ExcavationAssessment,
    InspectionTask,
    Report,
    User,
    UtilityAsset,
)

LIMITATIONS_TEXT = (
    "All underground asset geometries reflect historical, survey, or synthetic demonstration "
    "records stored in InvisibleCity and may contain positional, depth, or completeness gaps. "
    "Synthetic demonstration datasets represent fictional urban infrastructure and do NOT depict "
    "actual buried utilities. "
    + settings.SAFETY_WARNING
)


def _build_pdf(
    title: str,
    subtitle: str,
    metadata_lines: list[str],
    headers: list[str],
    rows: list[list[str]],
    methodology: str,
    sources_used: list[str],
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ICTitle",
        parent=styles["Heading1"],
        fontSize=17,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "ICSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#334155"),
        spaceAfter=6,
    )
    warn_style = ParagraphStyle(
        "ICWarn",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#9a3412"),
        backColor=colors.HexColor("#ffedd5"),
        borderColor=colors.HexColor("#fb923c"),
        borderWidth=0.7,
        borderPadding=6,
        spaceAfter=8,
    )
    section_style = ParagraphStyle(
        "ICSection",
        parent=styles["Heading3"],
        fontSize=10,
        textColor=colors.HexColor("#0f766e"),
        spaceBefore=8,
        spaceAfter=3,
    )
    body_style = ParagraphStyle("ICBody", parent=styles["Normal"], fontSize=8, leading=11)

    elements: list[Any] = [
        Paragraph(f"INVISIBLECITY — {title}", title_style),
        Paragraph(subtitle, sub_style),
        Paragraph(f"<b>SAFETY NOTICE:</b> {settings.SAFETY_WARNING}", warn_style),
    ]

    for line in metadata_lines:
        elements.append(Paragraph(line, body_style))
    elements.append(Spacer(1, 5 * mm))

    table_data = [headers] + [[str(c)[:90] for c in r] for r in rows[:150]]
    col_count = max(1, len(headers))
    col_width = (268 * mm) / col_count
    tbl = Table(table_data, colWidths=[col_width] * col_count, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 7.5),
                ("FONTSIZE", (0, 1), (-1, -1), 7),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(tbl)
    elements.append(Spacer(1, 5 * mm))

    elements.append(Paragraph("Data Sources", section_style))
    elements.append(Paragraph(", ".join(sources_used) if sources_used else "No registered sources.", body_style))
    elements.append(Paragraph("Methodology", section_style))
    elements.append(Paragraph(methodology, body_style))
    elements.append(Paragraph("Limitations & Disclaimer", section_style))
    elements.append(Paragraph(LIMITATIONS_TEXT, body_style))

    doc.build(elements)
    return buf.getvalue()


def _build_csv(
    title: str,
    headers: list[str],
    rows: list[list[str]],
    methodology: str,
    sources_used: list[str],
) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["InvisibleCity Report", title])
    writer.writerow(["Generated At (UTC)", datetime.now(timezone.utc).isoformat()])
    writer.writerow(["Data Sources", "; ".join(sources_used)])
    writer.writerow(["Methodology", methodology])
    writer.writerow(["Safety Notice", settings.SAFETY_WARNING])
    writer.writerow([])
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return buf.getvalue().encode("utf-8-sig")


def build_report_payload(
    db: Session,
    *,
    report_type: str,
    fmt: str,
    title: str | None = None,
    assessment_id: int | None = None,
    user: User | None = None,
) -> tuple[Report, bytes]:
    """Assemble database-driven report data, serialize PDF/CSV, and save Report metadata."""
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    sources_used = [s.name for s in db.query(DataSource).order_by(DataSource.name).all()]

    if report_type == "excavation_screening":
        if assessment_id:
            assessment = (
                db.query(ExcavationAssessment)
                .filter(ExcavationAssessment.id == assessment_id)
                .first()
            )
        else:
            assessment = (
                db.query(ExcavationAssessment)
                .order_by(ExcavationAssessment.created_at.desc())
                .first()
            )
        rep_title = title or (
            f"Excavation Screening Report - {assessment.assessment_uid}"
            if assessment
            else "Excavation Screening Report"
        )
        headers = [
            "Asset UID",
            "Name",
            "Utility",
            "Relationship",
            "Distance (m)",
            "Status",
            "Priority",
            "Explanation",
        ]
        if assessment:
            rows = [
                [
                    c.asset_uid_ref,
                    c.asset_name,
                    c.utility_type,
                    c.relationship_type,
                    f"{c.distance_m:.2f}",
                    c.verification_status,
                    f"{c.priority_score:.1f} ({c.priority_category})",
                    c.explanation,
                ]
                for c in assessment.conflicts
            ]
            meta = [
                f"<b>Generated:</b> {now_str} | <b>Assessment ID:</b> {assessment.assessment_uid}",
                f"<b>Site Name:</b> {assessment.name} | <b>Area:</b> {assessment.area_sqm:.1f} m² | <b>Review Buffer:</b> {assessment.buffer_distance_m:.1f} m",
                f"<b>Summary:</b> {assessment.summary}",
            ]
            summary = assessment.summary
        else:
            rows = []
            meta = [f"<b>Generated:</b> {now_str} | No excavation assessments recorded yet."]
            summary = "No excavation assessments available."
        methodology = (
            "PostGIS spatial screening using ST_Intersects and ST_DWithin in projected metric CRS "
            "(EPSG:32643). Affected records are scored using the heuristic inspection priority model."
        )

    elif report_type == "data_quality":
        issues = db.query(DataQualityIssue).order_by(DataQualityIssue.detected_at.desc()).all()
        rep_title = title or "Utility Data Quality Audit Report"
        headers = ["Issue ID", "Asset Ref", "Type", "Severity", "Status", "Explanation", "Action"]
        rows = [
            [
                i.issue_uid,
                i.asset_uid_ref,
                i.issue_type,
                i.severity,
                i.resolution_status,
                i.explanation,
                i.recommended_action,
            ]
            for i in issues
        ]
        open_cnt = sum(1 for i in issues if i.resolution_status in {"Open", "In Review"})
        summary = f"{len(issues)} total quality issue(s) recorded ({open_cnt} open/in review)."
        meta = [f"<b>Generated:</b> {now_str} | <b>{summary}</b>"]
        methodology = (
            "Automated validation checks covering missing mandatory fields, duplicate IDs, invalid/empty "
            "geometries, missing/incorrect CRS, stale records, missing provenance, and inconsistent attributes."
        )

    elif report_type == "inspection_priority":
        tasks = db.query(InspectionTask).order_by(InspectionTask.priority_score.desc()).all()
        rep_title = title or "Inspection Priority Queue Report"
        headers = ["Task ID", "Title", "Score", "Category", "Status", "Recommended Actions"]
        rows = [
            [
                t.task_uid,
                t.title,
                f"{t.priority_score:.1f}",
                t.priority_category,
                t.status,
                "; ".join(t.recommended_actions[:2]),
            ]
            for t in tasks
        ]
        high_cnt = sum(1 for t in tasks if t.priority_category in {"Critical", "High"})
        summary = f"{len(tasks)} inspection task(s) listed ({high_cnt} Critical/High heuristic priority)."
        meta = [f"<b>Generated:</b> {now_str} | <b>{summary}</b>"]
        methodology = (
            "Deterministic weighted heuristic scoring across uncertainty, quality issues, age, "
            "conflicting evidence, missing depth, utility criticality, and excavation proximity. "
            "Not a validated physical risk prediction."
        )

    else:  # utility_inventory
        assets = db.query(UtilityAsset).order_by(UtilityAsset.asset_uid).all()
        rep_title = title or "Underground Utility Asset Inventory Report"
        headers = [
            "Asset UID",
            "Name",
            "Utility",
            "Status",
            "Depth (m)",
            "Diameter (mm)",
            "Material",
            "Year",
            "Ward",
        ]
        rows = [
            [
                a.asset_uid,
                a.name,
                a.utility_type.name if a.utility_type else "",
                a.verification_status,
                f"{a.recorded_depth_m:.2f}" if a.recorded_depth_m is not None else "Missing",
                f"{a.diameter_mm:.0f}" if a.diameter_mm is not None else "-",
                a.material or "Missing",
                str(a.installation_year or "-"),
                a.ward_zone or "-",
            ]
            for a in assets
        ]
        summary = f"Inventory snapshot covering {len(assets)} utility record(s)."
        meta = [f"<b>Generated:</b> {now_str} | <b>Total Records:</b> {len(assets)}"]
        methodology = "Direct snapshot of registered utility asset records stored in PostGIS (EPSG:4326)."

    if fmt == "csv":
        content_bytes = _build_csv(rep_title, headers, rows, methodology, sources_used)
        ext = "csv"
    else:
        content_bytes = _build_pdf(
            rep_title,
            f"Generated {now_str} | Synthetic Demonstration Environment (Verify Field Records)",
            meta,
            headers,
            rows,
            methodology,
            sources_used,
        )
        ext = "pdf"

    report_uid = f"RPT-{uuid.uuid4().hex[:8].upper()}"
    file_name = f"{report_uid}_{report_type}.{ext}"
    report = Report(
        report_uid=report_uid,
        report_type=report_type,
        title=rep_title,
        format=ext,
        parameters={"assessment_id": assessment_id},
        summary=summary,
        data_sources_used=sources_used,
        methodology=methodology,
        limitations=LIMITATIONS_TEXT,
        file_name=file_name,
        created_by_id=user.id if user else None,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report, content_bytes
