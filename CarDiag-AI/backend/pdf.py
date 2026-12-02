from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Paragraph, SimpleDocTemplate


def render(report):
    data = BytesIO()
    doc = SimpleDocTemplate(
        data,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=19 * mm,
        title="CarDiag-AI diagnostic report",
    )
    styles = getSampleStyleSheet()
    styles["Title"].textColor = colors.HexColor("#103849")
    items = []

    def add(value, style="BodyText"):
        items.append(Paragraph(escape(str(value)), styles[style]))

    def heading(value):
        add(value, "Heading2")

    add("CarDiag-AI", "Title")
    add("Diagnostic consultation report", "Heading2")
    v = report["vehicle"]
    add(
        f"{v['year']} {v['manufacturer']} {v['model']} | {v['fuel']} | {v['transmission']} | {v['km']:,} km"
    )
    add(
        f"{report['created']} | {report['category']} | Record {report['id'][:8].upper()}"
    )
    for warning in report["warnings"]:
        heading("Safety alert")
        add(warning)
    heading(report["title"])
    if not report["results"]:
        add(report["reason"])
    for n, fault in enumerate(report["results"]):
        if n:
            heading("Other supported fault: " + fault["name"])
        add(
            f"{fault['confidence']} heuristic confidence ({fault['cf']:.2f}) | {fault['severity']} | {fault['system']}"
        )
        add(fault["explanation"])
        add("Next step: " + fault["advice"])
        add("Supporting rules: " + ", ".join(fault["rules"]))
    heading("Reported observations")
    for a in report["answers"]:
        add(f"{a['label']}: {a['value']}")
    if report["missing"]:
        add("Unverified observations: " + ", ".join(report["missing"]))
    heading("Reasoning trace")
    for row in report["trace"]["probes"]:
        add(
            f"{row['code']} - {row['status']}. Matched: {row['matched_text'] or 'none'}. Missing: {row['missing_text'] or 'none'}. Contradictions: {row['conflict_text'] or 'none'}."
        )
    for a in report["answers"]:
        if a.get("goal"):
            add(f"Verification for {a['goal']}: {a['label']} = {a['value']}.")
    heading("Scope")
    add(
        "Academic decision support. Confidence is an expert-assigned heuristic. It has not been calibrated as a probability. A professional inspection is required before repairs."
    )

    def footer(canvas, doc):
        canvas.setFont("Helvetica", 9)
        canvas.drawString(20 * mm, 10 * mm, "CarDiag-AI  /  Diagnostic report")
        canvas.drawRightString(190 * mm, 10 * mm, str(doc.page))

    doc.build(items, onFirstPage=footer, onLaterPages=footer)
    return data.getvalue()
