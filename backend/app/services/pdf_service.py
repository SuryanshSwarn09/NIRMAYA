"""ReportLab A4 PDF generators for signed prescriptions and diagnostic reports (IST + QR)."""

from datetime import datetime, timedelta, timezone
import hashlib
from io import BytesIO
from typing import Optional

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from app.core.config import settings

IST = timezone(timedelta(hours=5, minutes=30))


def format_ist(dt: Optional[datetime]) -> str:
    if dt is None:
        dt = datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(IST).strftime("%d %b %Y, %I:%M %p IST")


def _draw_qr(pdf: canvas.Canvas, value: str, x: float, y: float, size: float = 24 * mm) -> None:
    widget = qr.QrCodeWidget(value)
    bounds = widget.getBounds()
    w, h = bounds[2] - bounds[0], bounds[3] - bounds[1]
    drawing = Drawing(size, size, transform=[size / w, 0, 0, size / h, 0, 0])
    drawing.add(widget)
    renderPDF.draw(drawing, pdf, x, y)


def _header(pdf: canvas.Canvas, title: str, subtitle: str) -> float:
    width, height = A4
    pdf.setFillColorRGB(0.04, 0.30, 0.55)
    pdf.rect(0, height - 24 * mm, width, 24 * mm, stroke=0, fill=1)
    pdf.setFillColorRGB(1, 1, 1)
    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawString(18 * mm, height - 12 * mm, f"NIRMAYA  |  {title}")
    pdf.setFont("Helvetica", 9)
    pdf.drawString(18 * mm, height - 18 * mm, subtitle)
    pdf.setFillColorRGB(0.08, 0.08, 0.08)
    return height - 34 * mm


def render_prescription_pdf(
    *,
    rx_id: str,
    patient_name: str,
    doctor_name: str,
    doctor_reg_no: str,
    clinic_name: Optional[str],
    issued_at: Optional[datetime],
    medication_name: str,
    dosage_text: str,
    status: str,
    allergy_banner: Optional[str] = None,
    signature_hash: Optional[str] = None,
) -> bytes:
    buf = BytesIO()
    pdf = canvas.Canvas(buf, pagesize=A4)
    pdf.setTitle(f"NIRMAYA Prescription {rx_id}")
    y = _header(pdf, "Electronic Prescription", clinic_name or "Pilot Clinical Network")

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(18 * mm, y, f"Prescribing Doctor: {doctor_name}")
    pdf.setFont("Helvetica", 9)
    pdf.drawString(18 * mm, y - 5 * mm, f"Council Reg. No.: {doctor_reg_no or 'Unverified'}")
    pdf.drawString(120 * mm, y, f"Issued: {format_ist(issued_at)}")
    pdf.drawString(120 * mm, y - 5 * mm, f"Status: {status.upper()}")
    y -= 16 * mm

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(18 * mm, y, f"Patient: {patient_name}")
    y -= 10 * mm

    if allergy_banner:
        pdf.setFillColorRGB(0.99, 0.94, 0.94)
        pdf.rect(18 * mm, y - 6 * mm, 174 * mm, 9 * mm, stroke=1, fill=1)
        pdf.setFillColorRGB(0.65, 0.1, 0.1)
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(21 * mm, y - 2.5 * mm, f"ALLERGY ALERT: {allergy_banner[:95]}")
        pdf.setFillColorRGB(0.08, 0.08, 0.08)
        y -= 14 * mm

    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(18 * mm, y, "Rx — Prescribed Medication")
    y -= 7 * mm
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(20 * mm, y, medication_name[:90])
    y -= 6 * mm
    pdf.setFont("Helvetica", 10)
    pdf.drawString(20 * mm, y, (dosage_text or "Follow clinician instructions")[:110])

    digest = signature_hash or hashlib.sha256(f"{rx_id}|{doctor_reg_no}|{medication_name}".encode()).hexdigest()
    verify_url = f"{settings.FRONTEND_URL.rstrip('/')}/fhir?rx={rx_id}&hash={digest[:16]}"
    _draw_qr(pdf, verify_url, 18 * mm, 22 * mm)
    pdf.setFont("Helvetica", 8)
    pdf.drawString(46 * mm, 38 * mm, f"Prescription ID: {rx_id}")
    pdf.drawString(46 * mm, 33 * mm, f"SHA-256 Digest: {digest[:40]}...")
    pdf.drawString(46 * mm, 28 * mm, "Pilot document — verify hash digest via QR. Not Aadhaar eSign notarized.")
    pdf.save()
    return buf.getvalue()


def render_diagnostic_report_pdf(
    *,
    report_id: str,
    title: str,
    patient_name: str,
    performer_name: str,
    issued_at: Optional[datetime],
    status: str,
    conclusion: Optional[str],
    observations: list[tuple[str, str]],
) -> bytes:
    buf = BytesIO()
    pdf = canvas.Canvas(buf, pagesize=A4)
    pdf.setTitle(f"NIRMAYA Lab Report {report_id}")
    y = _header(pdf, "Diagnostic Report", performer_name or "Accredited Laboratory")

    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(18 * mm, y, title[:90])
    y -= 7 * mm
    pdf.setFont("Helvetica", 9)
    pdf.drawString(18 * mm, y, f"Patient: {patient_name}")
    pdf.drawString(120 * mm, y, f"Issued: {format_ist(issued_at)}")
    pdf.drawString(18 * mm, y - 5 * mm, f"Performer: {performer_name}")
    pdf.drawString(120 * mm, y - 5 * mm, f"Status: {status.upper()}")
    y -= 15 * mm

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(18 * mm, y, "Observations")
    y -= 6 * mm
    pdf.setFont("Helvetica", 9)
    if observations:
        for label, value in observations[:20]:
            pdf.drawString(20 * mm, y, f"- {label[:55]}: {value[:40]}")
            y -= 5.5 * mm
            if y < 60 * mm:
                break
    else:
        pdf.drawString(20 * mm, y, "No discrete numeric observations recorded.")
        y -= 6 * mm

    if conclusion:
        y -= 4 * mm
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(18 * mm, y, "Conclusion")
        y -= 5.5 * mm
        pdf.setFont("Helvetica", 9)
        pdf.drawString(20 * mm, y, conclusion[:110])

    digest = hashlib.sha256(f"{report_id}|{title}|{conclusion or ''}".encode()).hexdigest()
    verify_url = f"{settings.FRONTEND_URL.rstrip('/')}/fhir?report={report_id}&hash={digest[:16]}"
    _draw_qr(pdf, verify_url, 18 * mm, 22 * mm)
    pdf.setFont("Helvetica", 8)
    pdf.drawString(46 * mm, 38 * mm, f"Report ID: {report_id}")
    pdf.drawString(46 * mm, 33 * mm, f"SHA-256 Digest: {digest[:40]}...")
    pdf.drawString(46 * mm, 28 * mm, "Pilot laboratory report — verify digest via QR.")
    pdf.save()
    return buf.getvalue()
