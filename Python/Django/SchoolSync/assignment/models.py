from django.conf import settings
from django.db import models
from academics.models import SchoolClass, Subject
from student.models import Student
from utils.models import TimeStampedModel
from utils.validators import validate_upload_extension


class Assignment(TimeStampedModel):
    title = models.CharField(max_length=200)
    description = models.TextField()
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="assignments")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="assignments")
    attachment = models.FileField(
        upload_to="assignments/%Y/%m/",
        blank=True,
        null=True,
        validators=[validate_upload_extension],
    )
    due_date = models.DateTimeField()
    max_marks = models.DecimalField(max_digits=5, decimal_places=2, default=20)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="created_assignments"
    )

    class Meta:
        ordering = ("-due_date",)

    def __str__(self):
        return f"{self.title} ({self.school_class.name})"


class AssignmentSubmission(TimeStampedModel):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="assignment_submissions")
    file = models.FileField(
        upload_to="assignment_submissions/%Y/%m/",
        validators=[validate_upload_extension],
    )
    notes = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    is_late = models.BooleanField(default=False)
    marks_awarded = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["assignment", "student"], name="uniq_assignment_student_sub")
        ]
