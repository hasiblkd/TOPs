from io import BytesIO
import base64
import qrcode


def generate_qr_base64(payload: str) -> str:
    """Generate a base64-encoded PNG QR code data URI for digital IDs."""
    img = qrcode.make(payload)
    buf = BytesIO()
    img.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"
