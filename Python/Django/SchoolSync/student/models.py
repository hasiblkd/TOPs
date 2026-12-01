from django.conf import settings
from django.db import models
from academics.models import AcademicSession, SchoolClass, Section
from utils.id_generator import generate_unique_code
from utils.models import TimeStampedModel
from utils.validators import validate_upload_extension


class Student(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        PROMOTED = "PROMOTED", "Promoted"
        TRANSFERRED = "TRANSFERRED", "Transferred"
        INACTIVE = "INACTIVE", "Inactive"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    student_id = models.CharField(max_length=24, unique=True, db_index=True, blank=True)
    admission_number = models.CharField(max_length=30, unique=True, db_index=True, blank=True)
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.SET_NULL, null=True, blank=True, related_name="students"
    )
    section = models.ForeignKey(
        Section, on_delete=models.SET_NULL, null=True, blank=True, related_name="students"
    )
    roll_number = models.CharField(max_length=20, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(
        max_length=15,
        choices=[("MALE", "Male"), ("FEMALE", "Female"), ("OTHER", "Other")],
        blank=True,
    )
    blood_group = models.CharField(max_length=10, blank=True)
    address = models.TextField(blank=True)
    photo = models.ImageField(upload_to="student_photos/%Y/", blank=True, null=True)
    document = models.FileField(
        upload_to="student_docs/%Y/",
        blank=True,
        null=True,
        validators=[validate_upload_extension],
    )
    emergency_contact_name = models.CharField(max_length=120, blank=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        ordering = ("student_id",)
        indexes = [
            models.Index(fields=["school_class", "section"]),
        ]

    def save(self, *args, **kwargs):
        if not self.student_id:
            self.student_id = generate_unique_code("STU", Student, "student_id")
        if not self.admission_number:
            self.admission_number = generate_unique_code("ADM", Student, "admission_number")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student_id} - {self.user.get_full_name() or self.user.email}"


class StudentAcademicHistory(TimeStampedModel):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="academic_history")
    academic_session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT)
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT)
    section = models.ForeignKey(Section, on_delete=models.SET_NULL, null=True, blank=True)
    roll_number = models.CharField(max_length=20, blank=True)
    remarks = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ("-created_at",)
