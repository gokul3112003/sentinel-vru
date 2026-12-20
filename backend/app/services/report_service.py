"""Municipal Hazard Report exporter (structured JSON + ReportLab PDF)."""
from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.database import compute_analytics, list_hazards


def build_municipal_json(engine_status: dict) -> dict:
    analytics = compute_analytics(engine_status)
    hazards = list_hazards(limit=250)
    priority_hazards = [h.model_dump() for h in hazards if h.severity in ("critical", "high")]
    return {
        "report_type": "SENTINEL_VRU_MUNICIPAL_HAZARD_AUDIT",
        "schema_version": "1.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "prepared_for": "Urban Local Body / Greater Chennai Corporation / Traffic Police Engineering Cell",
        "challenge": "IIT Madras Road Safety Innovation Challenge & Hackathon 2027 — Protecting Two-Wheelers & Pedestrians",
        "summary": {
            "total_hazards_logged": analytics["total_hazards"],
            "high_and_critical_count": analytics["critical_count"] + analytics["high_count"],
            "avg_risk_score": analytics["avg_risk_score"],
            "trip_safety_score": analytics["trip_safety_score"],
            "hazards_avoided_estimate": analytics["hazards_avoided_estimate"],
            "unsynced_local_records": analytics["unsynced_hazards"],
            "breakdown_by_type": analytics["by_type"],
        },
        "priority_corridors": analytics["top_corridors"],
        "actionable_work_orders": priority_hazards[:60],
        "all_hazards": [h.model_dump() for h in hazards],
    }


def build_municipal_pdf(engine_status: dict) -> bytes:
    """Render crisp, print-ready Municipal Hazard Audit PDF for civic authorities."""
    data = build_municipal_json(engine_status)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title="Sentinel-VRU Municipal Hazard Audit Report",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SentinelTitle",
        parent=styles["Heading1"],
        fontSize=17,
        textColor=colors.HexColor("#111315"),
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "SentinelSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#4B5563"),
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "SentinelH2",
        parent=styles["Heading2"],
        fontSize=11.5,
        textColor=colors.HexColor("#111315"),
        spaceBefore=12,
        spaceAfter=6,
    )

    story = []
    story.append(Paragraph("SENTINEL-VRU | Municipal Road Hazard Audit", title_style))
    story.append(
        Paragraph(
            f"Generated: {data['generated_at'][:19].replace('T', ' ')} UTC  |  "
            "Theme: Protecting Two-Wheeler Riders & Pedestrians (IIT Madras 2027)",
            sub_style,
        )
    )

    s = data["summary"]
    kpi_data = [
        ["Trip Safety Score", "Total Hazards", "High / Critical", "Avg Risk", "Hazards Avoided"],
        [
            f"{s['trip_safety_score']} / 100",
            str(s["total_hazards_logged"]),
            str(s["high_and_critical_count"]),
            f"{s['avg_risk_score']}",
            str(s["hazards_avoided_estimate"]),
        ],
    ]
    kpi_tbl = Table(kpi_data, colWidths=[3.4 * cm] * 5)
    kpi_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#141619")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#F4F3EE")),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 1), (-1, 1), 12),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
            ]
        )
    )
    story.append(kpi_tbl)
    story.append(Spacer(1, 10))

    story.append(Paragraph("Priority VRU Blackspot Corridors", h2_style))
    cor_rows = [["Corridor", "Hazards", "Critical", "Avg Risk", "Peak Risk"]]
    for c in data["priority_corridors"]:
        cor_rows.append(
            [
                c["corridor"][:42],
                str(c["hazards"]),
                str(c["critical"]),
                str(c["avg_risk"]),
                str(c["max_risk"]),
            ]
        )
    cor_tbl = Table(cor_rows, colWidths=[8.5 * cm, 2.0 * cm, 2.0 * cm, 2.3 * cm, 2.3 * cm])
    cor_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F59E0B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#111315")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D1D5DB")),
                ("ALIGN", (1, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(cor_tbl)

    story.append(Paragraph("Actionable Civic Work Orders (High & Critical)", h2_style))
    wo_rows = [["Hazard", "Severity", "Risk", "GPS (Lat, Lng)", "Corridor", "Recommended Action"]]
    for h in data["actionable_work_orders"][:18]:
        wo_rows.append(
            [
                h["hazard_type"].replace("_", " ").title(),
                h["severity"].upper(),
                str(h["risk_score"]),
                f"{h['lat']:.4f}, {h['lng']:.4f}",
                h["corridor"][:24],
                (h["recommended_action"] or "Inspect site")[:32],
            ]
        )
    wo_tbl = Table(wo_rows, colWidths=[2.8 * cm, 1.8 * cm, 1.1 * cm, 2.8 * cm, 3.8 * cm, 4.8 * cm])
    wo_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#141619")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.2),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D1D5DB")),
                ("ALIGN", (1, 0), (2, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(wo_tbl)

    story.append(Spacer(1, 14))
    story.append(
        Paragraph(
            "Note: Edge-AI detections captured via Sentinel-VRU offline-first prototype. "
            "Field verification recommended prior to civil resurfacing or traffic calming works.",
            sub_style,
        )
    )

    doc.build(story)
    return buf.getvalue()
