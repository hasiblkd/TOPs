import os
from django.conf import settings
from django.core.exceptions import ValidationError


def validate_upload_extension(value, allowed_extensions=None):
    """Validate uploaded file extension and size against project security limits."""
    allowed = allowed_extensions or settings.ALLOWED_DOCUMENT_EXTENSIONS
    ext = os.path.splitext(value.name)[1].lower()
    if ext not in allowed:
        raise ValidationError(f"Unsupported file type '{ext}'. Allowed: {', '.join(allowed)}")
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if value.size > max_bytes:
        raise ValidationError(f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.")
