from django.conf import settings
from django.db import models
from utils.models import TimeStampedModel


class UploadedFile(models.Model):
    """Files (PDFs) a student uploads for AI processing."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="uploaded_files")
    file = models.FileField(upload_to="ai_uploads/%Y/%m/%d/")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    description = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.user.email} - {self.file.name}"


class PDFDocument(TimeStampedModel):
    """Full-text indexed PDF documents uploaded by users for search & AI context."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pdf_documents")
    uploaded_file = models.OneToOneField(
        UploadedFile, on_delete=models.SET_NULL, null=True, blank=True, related_name="pdf_document"
    )
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to="ai_pdfs/%Y/%m/%d/")
    extracted_text = models.TextField(blank=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.title} ({self.user.email})"


class AIQueryLog(TimeStampedModel):
    """Audit and study-tips history log for every AI Study Assistant interaction."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_queries")
    prompt = models.TextField()
    response = models.TextField()
    tags = models.CharField(max_length=150, blank=True, db_index=True, help_text="Comma-separated subject tags")
    uploaded_file = models.ForeignKey(
        UploadedFile, on_delete=models.SET_NULL, null=True, blank=True, related_name="queries"
    )

    class Meta:
        ordering = ("-created_at",)

    def tag_list(self):
        return [t.strip() for t in self.tags.split(",") if t.strip()]

    def __str__(self):
        return f"{self.user.email}: {self.prompt[:50]}"
