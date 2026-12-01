from django.db import models
from utils.models import TimeStampedModel


class SchoolSetting(TimeStampedModel):
    school_name = models.CharField(max_length=150, default="SchoolSync Academy")
    tagline = models.CharField(max_length=200, default="Modern Digital Campus ERP")
    address = models.TextField(blank=True)
    contact_email = models.EmailField(default="admin@schoolsync.local")
    contact_phone = models.CharField(max_length=25, blank=True)
    default_ai_daily_limit = models.PositiveIntegerField(default=20)
    whatsapp_notifications_enabled = models.BooleanField(default=True)
    logo = models.ImageField(upload_to="school_logo/", blank=True, null=True)

    def __str__(self):
        return self.school_name
