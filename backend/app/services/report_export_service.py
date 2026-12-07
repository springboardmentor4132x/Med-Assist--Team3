"""Private, in-memory report exports; user text is never treated as markup."""
import json
from html import escape
from io import BytesIO
from pathlib import Path
from threading import Lock

from fastapi import HTTPException

from app.schemas.reports import ReportDetail

_FONT_LOCK = Lock()
_PUNCTUATION = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-", "\u00a0": " ", "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2026": "...", "\u2022": "-"})


def export_json(report: ReportDetail) -> bytes:
    return json.dumps(report.model_dump(mode="json"), ensure_ascii=False, indent=2).encode("utf-8")


def export_html(report: ReportDetail) -> bytes:
    sources = "".join(
        f"<li><strong>{escape(source.kind.replace('_', ' '))} #{escape(str(source.id))}</strong> - {escape(source.recorded_at.isoformat())}<p>{escape(source.note)}</p></li>"
        for source in report.sources
    )
    sections = "".join(
        f"<section><h2>{escape(section.title)}</h2><dl>" + "".join(
            f"<div class='field'><dt>{escape(item.label)}</dt><dd>{escape(item.value)}</dd></div>" for item in section.fields
        ) + "</dl></section>" for section in report.sections
    )
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(report.title)}</title>
<style>@page{{size:A4;margin:18mm}}*{{box-sizing:border-box}}body{{max-width:900px;margin:0 auto;padding:24px;font:16px/1.6 system-ui,sans-serif;color:#0f172a;overflow-wrap:anywhere}}h1{{font-size:28px;line-height:1.2}}h2{{font-size:20px;color:#115e59;break-after:avoid}}header{{border-bottom:2px solid #0f766e;padding-bottom:16px}}.brand{{color:#0f766e;font-weight:700}}.meta,dt{{font-size:14px;color:#475569}}.notice{{padding:16px;background:#fef3c7;border:1px solid #f59e0b}}section{{border-top:1px solid #e2e8f0;margin-top:24px}}.field{{margin:12px 0;break-inside:avoid}}dd{{margin:4px 0 0;white-space:pre-wrap}}li{{margin:12px 0}}@media print{{body{{max-width:none;padding:0}}}}</style></head><body>
<header><p class="brand">MedAssist AI</p><h1>{escape(report.title)}</h1><p>{escape(report.patient.full_name)} - Patient #{report.patient.id}</p><p class="meta">Generated {escape(report.created_at.isoformat())}<br>Report ID: {escape(report.id)}</p></header>
<p class="notice">{escape(report.clinical_disclaimer)}</p>{sections}<section><h2>Source records</h2><ul>{sources or '<li>No earlier source records were available.</li>'}</ul></section></body></html>"""
    return html.encode("utf-8")


def export_pdf(report: ReportDetail) -> bytes:
    import reportlab
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer

    with _FONT_LOCK:
        if "MedAssistBody" not in pdfmetrics.getRegisteredFontNames():
            fonts = Path(reportlab.__file__).parent / "fonts"
            pdfmetrics.registerFont(TTFont("MedAssistBody", str(fonts / "Vera.ttf")))
            pdfmetrics.registerFont(TTFont("MedAssistBold", str(fonts / "VeraBd.ttf")))
    supported = pdfmetrics.getFont("MedAssistBody").face.charWidths
    styles = {
        "brand": ParagraphStyle("brand", fontName="MedAssistBold", fontSize=12, leading=18, textColor=colors.HexColor("#0f766e"), spaceAfter=8),
        "title": ParagraphStyle("title", fontName="MedAssistBold", fontSize=22, leading=28, textColor=colors.HexColor("#0f172a"), spaceAfter=12),
        "body": ParagraphStyle("body", fontName="MedAssistBody", fontSize=11, leading=16, textColor=colors.HexColor("#0f172a"), spaceAfter=9, splitLongWords=True),
        "meta": ParagraphStyle("meta", fontName="MedAssistBody", fontSize=9, leading=13, textColor=colors.HexColor("#475569"), spaceAfter=8, splitLongWords=True),
        "heading": ParagraphStyle("heading", fontName="MedAssistBold", fontSize=14, leading=20, textColor=colors.HexColor("#115e59"), spaceBefore=14, spaceAfter=8, keepWithNext=True),
        "label": ParagraphStyle("label", fontName="MedAssistBold", fontSize=10, leading=14, spaceBefore=5, spaceAfter=3, keepWithNext=True),
        "notice": ParagraphStyle("notice", fontName="MedAssistBody", fontSize=10, leading=15, borderColor=colors.HexColor("#f59e0b"), borderWidth=0.6, borderPadding=10, backColor=colors.HexColor("#fffbeb"), spaceBefore=10, spaceAfter=14),
    }
    flowables = []
    total_chars = 0

    def add(text: str, style: str = "body") -> None:
        nonlocal total_chars
        normalized = text.translate(_PUNCTUATION)
        total_chars += len(normalized)
        if total_chars > 250_000:
            raise HTTPException(413, "This report is too large for PDF export. Download HTML or JSON instead.")
        if any(ord(char) not in supported for char in normalized if char not in "\n\r\t"):
            raise HTTPException(422, "The PDF font cannot display some characters in this report. Download HTML or JSON to preserve all text.")
        markup = escape(normalized).replace("\n", "<br/>").replace("\r", "").replace("\t", "    ")
        flowables.append(Paragraph(markup, styles[style]))

    add("MedAssist AI", "brand")
    add(report.title, "title")
    add(f"{report.patient.full_name} - Patient #{report.patient.id}")
    add(f"Generated: {report.created_at.isoformat()}\nReport ID: {report.id}", "meta")
    add(report.clinical_disclaimer, "notice")
    for section in report.sections:
        start = len(flowables)
        add(section.title, "heading")
        for item in section.fields:
            add(item.label, "label")
            add(item.value)
        if len(section.fields) <= 2 and sum(len(item.label) + len(item.value) for item in section.fields) < 800:
            flowables[start:] = [KeepTogether(flowables[start:])]
    add("Source records", "heading")
    if not report.sources:
        add("No earlier source records were available.")
    for source in report.sources:
        add(f"{source.kind.replace('_', ' ').title()} #{source.id} - {source.recorded_at.isoformat()}", "label")
        add(source.note)
    flowables.append(Spacer(1, 6))
    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, rightMargin=46, leftMargin=46, topMargin=44, bottomMargin=46,
                                 title=report.title, author="MedAssist AI", pageCompression=1)

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("MedAssistBody", 8)
        canvas.setFillColor(colors.HexColor("#475569"))
        if doc.page > 1:
            canvas.drawString(46, A4[1] - 24, f"Patient #{report.patient.id} | Report {report.id}")
        canvas.drawString(46, 24, "MedAssist AI | Educational guidance; not a diagnosis")
        canvas.drawRightString(A4[0] - 46, 24, f"Page {doc.page}")
        canvas.restoreState()

    document.build(flowables, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
