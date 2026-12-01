from django import forms
from .models import FeeDiscount, FeePayment, FeeStructure


class FeeStructureForm(forms.ModelForm):
    class Meta:
        model = FeeStructure
        fields = ("title", "academic_session", "school_class", "amount", "due_date", "late_fine", "description")
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "academic_session": forms.Select(attrs={"class": "form-select"}),
            "school_class": forms.Select(attrs={"class": "form-select"}),
            "amount": forms.NumberInput(attrs={"class": "form-control"}),
            "due_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "late_fine": forms.NumberInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }


class FeePaymentForm(forms.ModelForm):
    class Meta:
        model = FeePayment
        fields = ("fee_structure", "student", "amount_paid", "fine_paid", "discount_applied", "payment_method", "status", "transaction_id")
        widgets = {
            "fee_structure": forms.Select(attrs={"class": "form-select"}),
            "student": forms.Select(attrs={"class": "form-select"}),
            "amount_paid": forms.NumberInput(attrs={"class": "form-control"}),
            "fine_paid": forms.NumberInput(attrs={"class": "form-control"}),
            "discount_applied": forms.NumberInput(attrs={"class": "form-control"}),
            "payment_method": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "transaction_id": forms.TextInput(attrs={"class": "form-control"}),
        }


class FeeDiscountForm(forms.ModelForm):
    class Meta:
        model = FeeDiscount
        fields = ("student", "title", "amount", "is_scholarship")
        widgets = {
            "student": forms.Select(attrs={"class": "form-select"}),
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "amount": forms.NumberInput(attrs={"class": "form-control"}),
            "is_scholarship": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
