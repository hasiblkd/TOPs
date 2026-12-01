from django.conf import settings
from django.db import models
from academics.models import SchoolClass, Section, Subject
from student.models import Student
from utils.models import TimeStampedModel


class Attendance(TimeStampedModel):
    class Status(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        ABSENT = "ABSENT", "Absent"
        LATE = "LATE", "Late"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attendances")
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.SET_NULL, null=True, blank=True, related_name="attendances"
    )
    section = models.ForeignKey(
        Section, on_delete=models.SET_NULL, null=True, blank=True, related_name="attendances"
    )
    subject = models.ForeignKey(
        Subject, on_delete=models.SET_NULL, null=True, blank=True, related_name="attendances"
    )
    date = models.DateField(db_index=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PRESENT)
    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="marked_attendances",
    )
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ("-date", "student__student_id")
        indexes = [
            models.Index(fields=["date", "student"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "date", "subject"],
                name="uniq_student_date_subject_attendance",
            )
        ]

    def __str__(self):
        return f"{self.student.student_id} - {self.date} ({self.status})"


class AttendanceCorrection(TimeStampedModel):
    class ApprovalStatus(models.TextChoices):
        PENDING = "PENDING", "Pending Review"
        TEACHER_APPROVED = "TEACHER_APPROVED", "Teacher Approved"
        APPROVED = "APPROVED", "Principal Approved"
        REJECTED = "REJECTED", "Rejected"

    attendance = models.ForeignKey(Attendance, on_delete=models.CASCADE, related_name="corrections")
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendance_corrections"
    )
    requested_status = models.CharField(max_length=10, choices=Attendance.Status.choices)
    reason = models.TextField()
    status = models.CharField(
        max_length=20, choices=ApprovalStatus.choices, default=ApprovalStatus.PENDING
    )
    teacher_reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teacher_reviewed_corrections",
    )
    principal_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="principal_approved_corrections",
    )

    class Meta:
        ordering = ("-created_at",)
