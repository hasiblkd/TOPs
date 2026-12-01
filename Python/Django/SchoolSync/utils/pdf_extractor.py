from io import BytesIO
from pdfminer.high_level import extract_text


def extract_text_from_pdf(file_obj) -> str:
    """Extract plain text from an uploaded PDF file in memory."""
    if not file_obj:
        return ""
    try:
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        raw = file_obj.read() if hasattr(file_obj, "read") else file_obj
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        if not raw:
            return ""
        text = extract_text(BytesIO(raw))
        return (text or "").strip()
    except Exception:
        return ""
