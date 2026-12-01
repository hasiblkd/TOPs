from django import forms
from django.db import transaction
from accounts.models import Role, User
from .models import Staff, StaffDuty, StaffLeave


class StaffCreateForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={"class": "form-control"}))
    first_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "form-control"}))
    last_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "form-control"}))
    phone = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Default: Staff@123"}),
    )
    department = forms.CharField(max_length=80, widget=forms.TextInput(attrs={"class": "form-control"}))
    designation = forms.CharField(max_length=80, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    salary = forms.DecimalField(max_digits=10, decimal_places=2, initial=0, widget=forms.NumberInput(attrs={"class": "form-control"}))
    joining_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}))

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email

    @transaction.atomic
    def save(self):
        d = self.cleaned_data
        user = User.objects.create_user(
            email=d["email"],
            password=d.get("password") or "Staff@123",
            first_name=d["first_name"],
            last_name=d["last_name"],
            phone=d.get("phone", ""),
        )
        user.add_role(Role.Code.STAFF)
        return Staff.objects.create(
            user=user,
            department=d["department"],
            designation=d.get("designation", ""),
            salary=d.get("salary") or 0,
            joining_date=d.get("joining_date"),
        )


class StaffLeaveForm(forms.ModelForm):
    class Meta:
        model = StaffLeave
        fields = ("start_date", "end_date", "reason")
        widgets = {
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "reason": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }


class StaffDutyForm(forms.ModelForm):
    class Meta:
        model = StaffDuty
        fields = ("staff", "title", "description", "due_date")
        widgets = {
            "staff": forms.Select(attrs={"class": "form-select"}),
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "due_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        }
