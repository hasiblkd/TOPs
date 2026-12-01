from django.conf import settings
from django.db import models
from utils.models import TimeStampedModel


class Book(TimeStampedModel):
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=150)
    category = models.CharField(max_length=80, default="General")
    isbn = models.CharField(max_length=30, unique=True)
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ("title",)

    def __str__(self):
        return f"{self.title} ({self.available_copies}/{self.total_copies})"


class BookIssue(TimeStampedModel):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="issues")
    borrower = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="book_issues")
    issue_date = models.DateField(auto_now_add=True)
    due_date = models.DateField()
    returned_at = models.DateField(null=True, blank=True)
    fine_amount = models.DecimalField(max_digits=7, decimal_places=2, default=0)

    class Meta:
        ordering = ("-issue_date",)
