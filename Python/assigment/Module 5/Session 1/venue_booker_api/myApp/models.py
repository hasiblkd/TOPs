from django.db import models

# Create your models here.

class Venus(models.Model):
    VENUE_TYPE=[
        ('HALL','Hall'),
        ('LAWN','Lawn'),
        ('TERRACE','Terrace')
    ]

    name=models.CharField(max_length=20)
    city=models.CharField(max_length=20)
    venue_type=models.CharField(max_length=20,choices=VENUE_TYPE)
    capacity=models.PositiveIntegerField()
    price_per_day=models.DecimalField(max_digits=10,decimal_places=2)
    is_outdoor=models.BooleanField(default=False)
    created_at=models.DateTimeField(auto_now_add=True)

    def __str__(self):
            return self.name