from django.conf import settings
from django.db import models
from utils.id_generator import generate_unique_code
from utils.models import TimeStampedModel


class Staff(TimeStampedModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="staff_profile",
    )
    staff_id = models.CharField(max_length=24, unique=True, db_index=True, blank=True)
    department = models.CharField(max_length=80, default="Administration")
    designation = models.CharField(max_length=80, blank=True)
    salary = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    joining_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ("staff_id",)
        verbose_name_plural = "Staff"

    def save(self, *args, **kwargs):
        if not self.staff_id:
            self.staff_id = generate_unique_code("STF", Staff, "staff_id")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.staff_id} - {self.user.get_full_name() or self.user.email}"


class StaffAttendance(TimeStampedModel):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE, related_name="attendances")
    date = models.DateField(db_index=True)
    status = models.CharField(
        max_length=10,
        choices=[("PRESENT", "Present"), ("ABSENT", "Absent"), ("LATE", "Late")],
        default="PRESENT",
    )

    class Meta:
        ordering = ("-date",)
        constraints = [
            models.UniqueConstraint(fields=["staff", "date"], name="uniq_staff_attendance_date")
        ]


class StaffLeave(TimeStampedModel):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE, related_name="leaves")
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(
        max_length=15,
        choices=[("PENDING", "Pending"), ("APPROVED", "Approved"), ("REJECTED", "Rejected")],
        default="PENDING",
    )

    class Meta:
        ordering = ("-created_at",)


class StaffDuty(TimeStampedModel):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE, related_name="duties")
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    due_date = models.DateField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)

    class Meta:
        ordering = ("is_completed", "due_date")
