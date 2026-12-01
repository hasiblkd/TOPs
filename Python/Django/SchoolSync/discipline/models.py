from django.conf import settings
from django.db import models
from student.models import Student
from utils.models import TimeStampedModel


class DisciplineRecord(TimeStampedModel):
    class RecordType(models.TextChoices):
        ACHIEVEMENT = "ACHIEVEMENT", "Achievement"
        INCIDENT = "INCIDENT", "Incident"
        WARNING = "WARNING", "Warning"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="discipline_records")
    record_type = models.CharField(max_length=15, choices=RecordType.choices, default=RecordType.ACHIEVEMENT)
    title = models.CharField(max_length=150)
    remarks = models.TextField()
    action_taken = models.CharField(max_length=200, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    notify_parent = models.BooleanField(default=True)

    class Meta:
        ordering = ("-created_at",)
