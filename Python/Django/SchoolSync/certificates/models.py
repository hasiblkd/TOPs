from django.conf import settings
from django.db import models
from student.models import Student
from utils.id_generator import generate_unique_code
from utils.models import TimeStampedModel


class Certificate(TimeStampedModel):
    class CertificateType(models.TextChoices):
        BONAFIDE = "BONAFIDE", "Bonafide Certificate"
        LEAVING = "LEAVING", "School Leaving Certificate"
        CHARACTER = "CHARACTER", "Character Certificate"
        TRANSFER = "TRANSFER", "Transfer Certificate"

    certificate_number = models.CharField(max_length=30, unique=True, db_index=True, blank=True)
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="certificates")
    certificate_type = models.CharField(max_length=20, choices=CertificateType.choices)
    issued_date = models.DateField(auto_now_add=True)
    remarks = models.TextField(blank=True)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ("-issued_date",)

    def save(self, *args, **kwargs):
        if not self.certificate_number:
            self.certificate_number = generate_unique_code("CERT", Certificate, "certificate_number")
        super().save(*args, **kwargs)
