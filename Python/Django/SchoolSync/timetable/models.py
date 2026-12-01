from django.core.exceptions import ValidationError
from django.db import models
from academics.models import SchoolClass, Section, Subject
from teacher.models import Teacher
from utils.models import TimeStampedModel


class TimetableEntry(TimeStampedModel):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"

    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="timetable_entries")
    section = models.ForeignKey(Section, on_delete=models.SET_NULL, null=True, blank=True, related_name="timetable_entries")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="timetable_entries")
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name="timetable_entries")
    day_of_week = models.IntegerField(choices=Weekday.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    classroom = models.CharField(max_length=50)

    class Meta:
        ordering = ("day_of_week", "start_time")

    def clean(self):
        if self.end_time <= self.start_time:
            raise ValidationError("End time must be after start time.")
        overlapping = TimetableEntry.objects.filter(
            day_of_week=self.day_of_week,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
        ).exclude(pk=self.pk)

        if overlapping.filter(teacher=self.teacher).exists():
            raise ValidationError("Conflict detected: This teacher is already scheduled at this time.")
        if overlapping.filter(classroom__iexact=self.classroom).exists():
            raise ValidationError("Conflict detected: This classroom is already occupied at this time.")

    def __str__(self):
        return f"{self.get_day_of_week_display()} {self.start_time}-{self.end_time} | {self.school_class.name} | {self.subject.name}"
