from django.conf import settings
from django.db import models
from academics.models import AcademicSession, SchoolClass
from student.models import Student
from utils.id_generator import generate_unique_code
from utils.models import TimeStampedModel


class FeeStructure(TimeStampedModel):
    title = models.CharField(max_length=150)
    academic_session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT, related_name="fee_structures")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="fee_structures")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    late_fine = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ("due_date",)

    def __str__(self):
        return f"{self.title} - {self.school_class.name} ({self.amount})"


class FeeDiscount(TimeStampedModel):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="fee_discounts")
    title = models.CharField(max_length=120)  # e.g. Merit Scholarship
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    is_scholarship = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.student.student_id} - {self.title} (-{self.amount})"


class FeePayment(TimeStampedModel):
    class PaymentStatus(models.TextChoices):
        PAID = "PAID", "Paid"
        PARTIAL = "PARTIAL", "Partial"
        PENDING = "PENDING", "Pending"

    class PaymentMethod(models.TextChoices):
        ONLINE = "ONLINE", "Online Gateway"
        CASH = "CASH", "Cash"
        CARD = "CARD", "Card"
        BANK = "BANK", "Bank Transfer"

    fee_structure = models.ForeignKey(FeeStructure, on_delete=models.CASCADE, related_name="payments")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="fee_payments")
    receipt_number = models.CharField(max_length=30, unique=True, db_index=True, blank=True)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    fine_paid = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    discount_applied = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=15, choices=PaymentMethod.choices, default=PaymentMethod.ONLINE)
    status = models.CharField(max_length=15, choices=PaymentStatus.choices, default=PaymentStatus.PAID)
    transaction_id = models.CharField(max_length=80, blank=True)
    payment_date = models.DateField(auto_now_add=True, db_index=True)
    collected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["student", "payment_date"]),
        ]

    def save(self, *args, **kwargs):
        if not self.receipt_number:
            self.receipt_number = generate_unique_code("RCPT", FeePayment, "receipt_number")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.receipt_number} - {self.student.student_id} ({self.amount_paid})"
