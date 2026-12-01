from django.conf import settings
from django.db import models
from utils.id_generator import generate_unique_code
from utils.models import TimeStampedModel
from utils.validators import validate_upload_extension


class Teacher(TimeStampedModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="teacher_profile",
    )
    teacher_id = models.CharField(max_length=24, unique=True, db_index=True, blank=True)
    qualification = models.CharField(max_length=120, blank=True)
    experience_years = models.PositiveIntegerField(default=0)
    specialization = models.CharField(max_length=120, blank=True)
    address = models.TextField(blank=True)
    joining_date = models.DateField(null=True, blank=True)
    document = models.FileField(
        upload_to="teacher_docs/%Y/",
        blank=True,
        null=True,
        validators=[validate_upload_extension],
    )

    class Meta:
        ordering = ("teacher_id",)

    def save(self, *args, **kwargs):
        if not self.teacher_id:
            self.teacher_id = generate_unique_code("TCH", Teacher, "teacher_id")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.teacher_id} - {self.user.get_full_name() or self.user.email}"


class TeacherAttendance(TimeStampedModel):
    class Status(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        ABSENT = "ABSENT", "Absent"
        LATE = "LATE", "Late"

    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name="attendances")
    date = models.DateField(db_index=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PRESENT)

    class Meta:
        ordering = ("-date",)
        constraints = [
            models.UniqueConstraint(fields=["teacher", "date"], name="uniq_teacher_attendance_date")
        ]


class TeacherLeave(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name="leaves")
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_teacher_leaves",
    )

    class Meta:
        ordering = ("-created_at",)
