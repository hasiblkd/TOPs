from django.conf import settings
from django.db import models
from utils.models import TimeStampedModel


class Complaint(TimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        RESOLVED = "RESOLVED", "Resolved"

    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="complaints")
    category = models.CharField(
        max_length=30,
        choices=[("COMPLAINT", "Complaint"), ("FEEDBACK", "Feedback"), ("SAFETY", "Safety / Emergency")],
        default="COMPLAINT",
    )
    subject = models.CharField(max_length=150)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    resolution_notes = models.TextField(blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="resolved_complaints"
    )

    class Meta:
        ordering = ("-created_at",)
