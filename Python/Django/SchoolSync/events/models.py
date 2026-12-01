from django.conf import settings
from django.db import models
from utils.models import TimeStampedModel


class Event(TimeStampedModel):
    class EventType(models.TextChoices):
        ANNUAL = "ANNUAL", "Annual Function"
        SPORTS = "SPORTS", "Sports"
        HOLIDAY = "HOLIDAY", "Holiday"
        PTM = "PTM", "Parent-Teacher Meeting"
        ACADEMIC = "ACADEMIC", "Academic"

    title = models.CharField(max_length=150)
    event_type = models.CharField(max_length=20, choices=EventType.choices, default=EventType.ACADEMIC)
    start_date = models.DateField(db_index=True)
    end_date = models.DateField(null=True, blank=True)
    location = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ("start_date",)

    def __str__(self):
        return f"{self.title} ({self.start_date})"
