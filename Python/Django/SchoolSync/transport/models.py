from django.db import models
from student.models import Student
from utils.models import TimeStampedModel


class Driver(TimeStampedModel):
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=25)
    license_number = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return f"{self.name} ({self.phone})"


class Bus(TimeStampedModel):
    bus_number = models.CharField(max_length=30, unique=True)
    registration_number = models.CharField(max_length=40, unique=True)
    capacity = models.PositiveIntegerField(default=40)
    driver = models.ForeignKey(Driver, on_delete=models.SET_NULL, null=True, blank=True, related_name="buses")
    gps_device_id = models.CharField(max_length=60, blank=True)

    class Meta:
        verbose_name_plural = "Buses"

    def __str__(self):
        return f"{self.bus_number} ({self.registration_number})"


class Route(TimeStampedModel):
    name = models.CharField(max_length=120, unique=True)
    bus = models.ForeignKey(Bus, on_delete=models.SET_NULL, null=True, blank=True, related_name="routes")
    monthly_fee = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    stops_summary = models.TextField(blank=True, help_text="Comma-separated stop names & times")

    def __str__(self):
        return self.name


class StudentTransportAllocation(TimeStampedModel):
    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name="transport_allocation")
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="allocations")
    pickup_stop = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)
