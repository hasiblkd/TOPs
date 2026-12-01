from django.conf import settings
from django.db import models
from student.models import Student
from utils.id_generator import generate_unique_code
from utils.models import TimeStampedModel


class Parent(TimeStampedModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="parent_profile",
    )
    parent_id = models.CharField(max_length=24, unique=True, db_index=True, blank=True)
    occupation = models.CharField(max_length=120, blank=True)
    alternate_phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    class Meta:
        ordering = ("parent_id",)

    def save(self, *args, **kwargs):
        if not self.parent_id:
            self.parent_id = generate_unique_code("PAR", Parent, "parent_id")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.parent_id} - {self.user.get_full_name() or self.user.email}"


class ParentStudent(TimeStampedModel):
    class Relationship(models.TextChoices):
        FATHER = "FATHER", "Father"
        MOTHER = "MOTHER", "Mother"
        GUARDIAN = "GUARDIAN", "Guardian"

    parent = models.ForeignKey(Parent, on_delete=models.CASCADE, related_name="student_links")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="parent_links")
    relationship_type = models.CharField(
        max_length=20, choices=Relationship.choices, default=Relationship.GUARDIAN
    )
    is_primary = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_parent_links",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["parent", "student"], name="uniq_parent_student_link"),
        ]

    def __str__(self):
        return f"{self.parent.parent_id} -> {self.student.student_id} ({self.relationship_type})"
