from django.conf import settings
from django.db import models
from utils.models import TimeStampedModel
from utils.validators import validate_upload_extension


class AcademicSession(TimeStampedModel):
    name = models.CharField(max_length=50, unique=True)  # e.g. 2026-2027
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ("-start_date",)

    def __str__(self):
        return f"{self.name} ({'Current' if self.is_current else 'Archived'})"


class SchoolClass(TimeStampedModel):
    name = models.CharField(max_length=50)  # e.g. Grade 10
    code = models.CharField(max_length=20, unique=True)
    academic_session = models.ForeignKey(
        AcademicSession, on_delete=models.PROTECT, related_name="classes"
    )
    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ("order", "name")
        verbose_name = "Class"
        verbose_name_plural = "Classes"

    def __str__(self):
        return f"{self.name} ({self.academic_session.name})"


class Section(TimeStampedModel):
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.CASCADE, related_name="sections"
    )
    name = models.CharField(max_length=20)  # e.g. A, B
    capacity = models.PositiveIntegerField(default=40)
    class_teacher = models.ForeignKey(
        "teacher.Teacher",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="homeroom_sections",
    )

    class Meta:
        ordering = ("school_class__order", "name")
        constraints = [
            models.UniqueConstraint(fields=["school_class", "name"], name="uniq_class_section"),
        ]

    def __str__(self):
        return f"{self.school_class.name} - {self.name}"


class Subject(TimeStampedModel):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return f"{self.code} - {self.name}"


class ClassSubject(TimeStampedModel):
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.CASCADE, related_name="class_subjects"
    )
    subject = models.ForeignKey(
        Subject, on_delete=models.CASCADE, related_name="class_subjects"
    )
    teacher = models.ForeignKey(
        "teacher.Teacher",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_subjects",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["school_class", "subject"], name="uniq_class_subject"),
        ]

    def __str__(self):
        return f"{self.school_class.name} | {self.subject.name}"


class GradingRule(TimeStampedModel):
    grade = models.CharField(max_length=5, unique=True)
    min_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    max_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    is_passing = models.BooleanField(default=True)
    remarks = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ("-min_percentage",)

    def __str__(self):
        return f"{self.grade} ({self.min_percentage}% - {self.max_percentage}%)"


class StudyMaterial(TimeStampedModel):
    class MaterialType(models.TextChoices):
        NOTES = "NOTES", "Notes / PDF"
        PRESENTATION = "PPT", "Presentation"
        QUESTION_PAPER = "PAPER", "Previous Question Paper"
        REFERENCE = "REF", "Reference Resource"

    title = models.CharField(max_length=200)
    material_type = models.CharField(
        max_length=15, choices=MaterialType.choices, default=MaterialType.NOTES
    )
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.CASCADE, related_name="study_materials"
    )
    subject = models.ForeignKey(
        Subject, on_delete=models.CASCADE, related_name="study_materials"
    )
    file = models.FileField(
        upload_to="study_materials/%Y/%m/",
        validators=[validate_upload_extension],
    )
    description = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="study_materials"
    )

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.title} ({self.school_class.name} - {self.subject.name})"
