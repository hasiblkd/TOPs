import csv
from io import BytesIO
from django.http import HttpResponse
import openpyxl
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def csv_response(filename: str, headers: list[str], rows) -> HttpResponse:
    """Stream tabular data as a downloadable UTF-8 CSV file."""
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return response


def excel_response(filename: str, sheet_title: str, headers: list[str], rows) -> HttpResponse:
    """Stream tabular data as a downloadable Excel (.xlsx) workbook."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet_title[:31]
    ws.append(headers)
    for row in rows:
        ws.append(list(row))
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


def simple_pdf_response(filename: str, title: str, lines: list[str]) -> HttpResponse:
    """Render a clean PDF report/certificate using ReportLab."""
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    p.setTitle(title)
    p.setFont("Helvetica-Bold", 18)
    p.drawString(50, height - 60, "SchoolSync")
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, height - 90, title)
    p.line(50, height - 100, width - 50, height - 100)
    y = height - 130
    p.setFont("Helvetica", 11)
    for line in lines:
        if y < 60:
            p.showPage()
            p.setFont("Helvetica", 11)
            y = height - 60
        p.drawString(50, y, str(line)[:100])
        y -= 20
    p.showPage()
    p.save()
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
