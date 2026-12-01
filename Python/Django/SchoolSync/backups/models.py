from django.conf import settings
from django.db import models
from utils.models import TimeStampedModel


class BackupRecord(TimeStampedModel):
    class TriggerType(models.TextChoices):
        MANUAL = "MANUAL", "Manual"
        SCHEDULED = "SCHEDULED", "Scheduled"

    file_path = models.CharField(max_length=500)
    size_bytes = models.BigIntegerField(default=0)
    trigger_type = models.CharField(max_length=15, choices=TriggerType.choices, default=TriggerType.MANUAL)
    status = models.CharField(max_length=20, default="COMPLETED")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        ordering = ("-created_at",)
