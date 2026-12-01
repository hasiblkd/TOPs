from django.db import models
from utils.models import TimeStampedModel


class InventoryItem(TimeStampedModel):
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=80, default="Equipment")
    quantity = models.PositiveIntegerField(default=1)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    location = models.CharField(max_length=120, blank=True)
    condition = models.CharField(
        max_length=20,
        choices=[("GOOD", "Good"), ("MAINTENANCE", "Needs Maintenance"), ("RETIRED", "Retired")],
        default="GOOD",
    )
    last_purchased = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return f"{self.name} (Qty: {self.quantity})"
