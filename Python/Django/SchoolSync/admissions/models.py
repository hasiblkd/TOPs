from django.conf import settings
from django.db import models
from academics.models import SchoolClass
from utils.id_generator import generate_unique_code
from utils.models import TimeStampedModel
from utils.validators import validate_upload_extension


class AdmissionApplication(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending Review"
        VERIFIED = "VERIFIED", "Documents Verified"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    application_number = models.CharField(max_length=30, unique=True, db_index=True, blank=True)
    applicant_name = models.CharField(max_length=150)
    applicant_email = models.EmailField()
    phone = models.CharField(max_length=25)
    applying_class = models.ForeignKey(SchoolClass, on_delete=models.SET_NULL, null=True, blank=True)
    guardian_name = models.CharField(max_length=150)
    document = models.FileField(
        upload_to="admissions/%Y/",
        blank=True,
        null=True,
        validators=[validate_upload_extension],
    )
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ("-created_at",)

    def save(self, *args, **kwargs):
        if not self.application_number:
            self.application_number = generate_unique_code("APP", AdmissionApplication, "application_number")
        super().save(*args, **kwargs)
