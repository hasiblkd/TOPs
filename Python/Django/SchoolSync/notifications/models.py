from django.conf import settings
from django.db import models
from utils.models import TimeStampedModel


class WhatsAppConsent(TimeStampedModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="whatsapp_consent"
    )
    phone_number = models.CharField(max_length=25)
    opted_in = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.email} ({'Opted In' if self.opted_in else 'Opted Out'})"


class Notification(TimeStampedModel):
    class Channel(models.TextChoices):
        IN_APP = "IN_APP", "In-App"
        EMAIL = "EMAIL", "Email"
        WHATSAPP = "WHATSAPP", "WhatsApp"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        SENT = "SENT", "Sent"
        FAILED = "FAILED", "Failed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    channel = models.CharField(max_length=15, choices=Channel.choices, default=Channel.IN_APP)
    title = models.CharField(max_length=200)
    message = models.TextField()
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    is_read = models.BooleanField(default=False, db_index=True)
    dedup_key = models.CharField(max_length=120, blank=True, db_index=True)
    retry_count = models.PositiveSmallIntegerField(default=0)
    error_message = models.TextField(blank=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"[{self.channel}] {self.title} -> {self.user.email}"


class Announcement(TimeStampedModel):
    title = models.CharField(max_length=200)
    body = models.TextField()
    target_role = models.CharField(
        max_length=20,
        choices=[
            ("ALL", "Everyone"),
            ("STUDENT", "Students"),
            ("PARENT", "Parents"),
            ("TEACHER", "Teachers"),
            ("STAFF", "Staff"),
        ],
        default="ALL",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="announcements"
    )

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.title
