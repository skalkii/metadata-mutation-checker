"""Render a MetadataReport as a styled PDF using reportlab.

Visual language matches the React UI: warm canvas background with coral
accents, serif headings, monospace metadata values. The output is suitable
for emailing to a non-technical reviewer."""

from __future__ import annotations

import html
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models import Finding, MetadataReport, RiskLevel, Severity


def _para(text: str, style) -> Paragraph:
    """Build a Paragraph from text that may contain attacker-controlled data.

    reportlab's Paragraph engine parses a subset of XML/HTML markup (``<b>``,
    ``<font>``, ``<a href=...>`` etc.). Metadata strings extracted from
    user-uploaded PDFs flow into the rule explanations, so we HTML-escape
    every Paragraph body before rendering to prevent markup or hyperlink
    injection into the generated report.
    """
    return Paragraph(html.escape(text), style)


def _markup(text: str, style) -> Paragraph:
    """Build a Paragraph that intentionally uses our own markup (no escaping).

    Use only with hard-coded template strings, never with user-controlled
    values. To embed dynamic content safely, escape it before passing it in.
    """
    return Paragraph(text, style)

# Palette mirrors the frontend (warm canvas + coral + warm risk hues).
COLOR_INK = colors.HexColor("#1F1E1A")
COLOR_INK_SOFT = colors.HexColor("#3D3A33")
COLOR_INK_MUTED = colors.HexColor("#6B6760")
COLOR_INK_FAINT = colors.HexColor("#A8A29A")
COLOR_RULE = colors.HexColor("#E8E4D8")
COLOR_CARD = colors.HexColor("#FFFFFF")
COLOR_CANVAS = colors.HexColor("#FAF9F5")
COLOR_CANVAS_SUBTLE = colors.HexColor("#F5F2E9")
COLOR_CORAL = colors.HexColor("#C96442")

RISK_BG: dict[RiskLevel, colors.Color] = {
    RiskLevel.LOW: colors.HexColor("#EEF3EB"),
    RiskLevel.MEDIUM: colors.HexColor("#FAF1DE"),
    RiskLevel.HIGH: colors.HexColor("#F8E5DD"),
}
RISK_FG: dict[RiskLevel, colors.Color] = {
    RiskLevel.LOW: colors.HexColor("#3F5C32"),
    RiskLevel.MEDIUM: colors.HexColor("#7A4F0E"),
    RiskLevel.HIGH: colors.HexColor("#7C2D14"),
}
SEVERITY_BG: dict[Severity, colors.Color] = {
    Severity.LOW: RISK_BG[RiskLevel.LOW],
    Severity.MEDIUM: RISK_BG[RiskLevel.MEDIUM],
    Severity.HIGH: RISK_BG[RiskLevel.HIGH],
}
SEVERITY_FG: dict[Severity, colors.Color] = {
    Severity.LOW: RISK_FG[RiskLevel.LOW],
    Severity.MEDIUM: RISK_FG[RiskLevel.MEDIUM],
    Severity.HIGH: RISK_FG[RiskLevel.HIGH],
}


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    body = ParagraphStyle(
        "Body",
        parent=base["BodyText"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=COLOR_INK_SOFT,
        alignment=TA_LEFT,
    )
    return {
        "title": ParagraphStyle(
            "Title", parent=base["Title"], fontName="Times-Bold",
            fontSize=22, leading=26, textColor=COLOR_INK, alignment=TA_LEFT,
            spaceAfter=8,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle", parent=body, fontSize=10, leading=14,
            textColor=COLOR_INK_MUTED,
        ),
        "h2": ParagraphStyle(
            "H2", parent=base["Heading2"], fontName="Times-Bold",
            fontSize=13, leading=16, textColor=COLOR_INK, alignment=TA_LEFT,
            spaceBefore=4, spaceAfter=6,
        ),
        "body": body,
        "label": ParagraphStyle(
            "Label", parent=body, fontSize=9, leading=12,
            textColor=COLOR_INK_MUTED, fontName="Helvetica",
        ),
        "value": ParagraphStyle(
            "Value", parent=body, fontSize=9, leading=12,
            textColor=COLOR_INK_SOFT, fontName="Courier",
        ),
        "finding_title": ParagraphStyle(
            "FindingTitle", parent=body, fontSize=10, leading=13,
            textColor=COLOR_INK, fontName="Helvetica-Bold", spaceAfter=2,
        ),
        "finding_meta": ParagraphStyle(
            "FindingMeta", parent=body, fontSize=8.5, leading=11,
            textColor=COLOR_INK_MUTED,
        ),
        "rule_id": ParagraphStyle(
            "RuleId", parent=body, fontSize=8, leading=10,
            textColor=COLOR_INK_FAINT, fontName="Courier",
        ),
        "small": ParagraphStyle(
            "Small", parent=body, fontSize=8.5, leading=11,
            textColor=COLOR_INK_FAINT,
        ),
    }


def _risk_pill(level: RiskLevel, score: int, styles) -> Table:
    # level.value and score are typed enum / int — safe to embed as markup.
    label = _markup(
        f"<b>{html.escape(level.value)} risk</b> &nbsp;·&nbsp; "
        f'<font color="#6B6760">score</font> '
        f"<font face='Courier'>{int(score)}</font>"
        f"<font color='#A8A29A'> / 100</font>",
        styles["body"],
    )
    tbl = Table([[label]], colWidths=[3.0 * inch])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), RISK_BG[level]),
                ("BOX", (0, 0), (-1, -1), 0.5, RISK_FG[level]),
                ("TEXTCOLOR", (0, 0), (-1, -1), RISK_FG[level]),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return tbl


def _format_value(value: Any) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    text = str(value).strip()
    return text if text else "—"


def _metadata_table(report: MetadataReport, styles) -> Table:
    meta = report.extracted_metadata
    rows = [
        ("File name", meta.file_name),
        ("File size", _format_bytes(meta.file_size_bytes)),
        ("File type", meta.file_type),
        ("PDF version", meta.pdf_version),
        ("Pages", meta.page_count),
        ("Encrypted", meta.encrypted),
        ("Created", meta.created_date),
        ("Created (raw)", meta.created_date_raw),
        ("Modified", meta.modified_date),
        ("Modified (raw)", meta.modified_date_raw),
        ("Author", meta.author),
        ("Creator", meta.creator),
        ("Producer", meta.producer),
        ("Title", meta.title),
        ("Subject", meta.subject),
        ("Keywords", meta.keywords),
        ("Has XMP", meta.has_xmp),
        ("Incremental updates", meta.has_incremental_updates),
    ]
    data = [
        [_para(label, styles["label"]),
         _para(_format_value(value), styles["value"])]
        for label, value in rows
    ]
    tbl = Table(data, colWidths=[1.8 * inch, 4.7 * inch])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_CARD),
                ("BOX", (0, 0), (-1, -1), 0.5, COLOR_RULE),
                ("LINEBELOW", (0, 0), (-1, -2), 0.4, COLOR_RULE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return tbl


def _format_bytes(n: int) -> str:
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / 1024 / 1024:.2f} MB"


_SEV_ORDER = {Severity.HIGH: 0, Severity.MEDIUM: 1, Severity.LOW: 2}


def _findings_block(findings: list[Finding], styles, simple: bool) -> list:
    if not findings:
        return [
            _info_box(
                "No notable indicators were detected.",
                bg=RISK_BG[RiskLevel.LOW],
                fg=RISK_FG[RiskLevel.LOW],
                styles=styles,
            ),
        ]
    sorted_findings = sorted(
        findings,
        key=lambda f: (_SEV_ORDER[f.severity], -f.confidence),
    )
    flow = []
    for f in sorted_findings:
        flow.append(_finding_card(f, styles, simple))
        flow.append(Spacer(1, 6))
    return flow


def _finding_card(f: Finding, styles, simple: bool) -> Table:
    header = Table(
        [
            [
                _para(f.title, styles["finding_title"]),
                _markup(
                    f"<b>{html.escape(f.severity.value)}</b> &nbsp;·&nbsp; "
                    f"{round(f.confidence * 100)}% confidence",
                    styles["finding_meta"],
                ),
                _para(f.rule_id, styles["rule_id"]),
            ]
        ],
        colWidths=[3.0 * inch, 1.8 * inch, 1.7 * inch],
    )
    header.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (-1, 0), (-1, 0), "RIGHT"),
                ("ALIGN", (1, 0), (1, 0), "LEFT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    body_text = f.simple_explanation if simple else f.explanation
    body_para = _para(body_text, styles["body"])
    card = Table([[header], [body_para]], colWidths=[6.5 * inch])
    card.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_CARD),
                ("BOX", (0, 0), (-1, -1), 0.5, COLOR_RULE),
                ("LINEBEFORE", (0, 0), (0, -1), 2.5, SEVERITY_FG[f.severity]),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return card


def _info_box(text: str, bg, fg, styles) -> Table:
    para = _para(text, styles["body"])
    tbl = Table([[para]], colWidths=[6.5 * inch])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg),
                ("BOX", (0, 0), (-1, -1), 0.5, fg),
                ("TEXTCOLOR", (0, 0), (-1, -1), fg),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return tbl


def _draw_canvas_background(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFillColor(COLOR_CANVAS)
    canvas.rect(0, 0, doc.pagesize[0], doc.pagesize[1], fill=1, stroke=0)
    # Subtle footer
    canvas.setFillColor(COLOR_INK_FAINT)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(
        doc.leftMargin,
        0.5 * inch,
        "Metadata Mutation Checker — signals, not verdicts.",
    )
    canvas.drawRightString(
        doc.pagesize[0] - doc.rightMargin,
        0.5 * inch,
        f"Page {doc.page}",
    )
    canvas.restoreState()


def render_report_pdf(report: MetadataReport, *, simple: bool = False) -> bytes:
    """Render the report as a PDF and return the raw bytes.

    When ``simple=True`` each finding's plain-language explanation is used
    instead of the technical form."""
    styles = _styles()
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=LETTER,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=f"Metadata report — {report.document_name}",
        author="Metadata Mutation Checker",
    )

    flow: list = []
    flow.append(_markup("Metadata Analysis Report", styles["title"]))
    flow.append(_para(report.document_name, styles["subtitle"]))
    flow.append(Spacer(1, 10))
    flow.append(_risk_pill(report.metadata_risk_level, report.metadata_risk_score, styles))
    flow.append(Spacer(1, 12))
    flow.append(_para(report.summary, styles["body"]))
    flow.append(Spacer(1, 14))

    flow.append(_markup("Extracted metadata", styles["h2"]))
    flow.append(_metadata_table(report, styles))
    flow.append(Spacer(1, 16))

    flow.append(
        _markup(
            f"Findings ({len(report.findings)})",
            styles["h2"],
        )
    )
    flow.append(_markup(
        f"<i>{'Plain-language' if simple else 'Technical'} explanations.</i>",
        styles["small"],
    ))
    flow.append(Spacer(1, 6))
    flow.extend(_findings_block(report.findings, styles, simple=simple))
    flow.append(Spacer(1, 12))

    flow.append(_markup("Recommended action", styles["h2"]))
    flow.append(
        _info_box(
            report.recommended_action,
            bg=COLOR_CANVAS_SUBTLE,
            fg=COLOR_INK_SOFT,
            styles=styles,
        )
    )

    doc.build(
        flow,
        onFirstPage=_draw_canvas_background,
        onLaterPages=_draw_canvas_background,
    )
    return buf.getvalue()
