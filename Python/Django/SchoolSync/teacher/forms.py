from django import forms
from django.db import transaction
from accounts.models import Role, User
from .models import Teacher, TeacherLeave


class TeacherCreateForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={"class": "form-control"}))
    first_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "form-control"}))
    last_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "form-control"}))
    phone = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Default: Teacher@123"}),
    )
    qualification = forms.CharField(max_length=120, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    experience_years = forms.IntegerField(min_value=0, initial=0, widget=forms.NumberInput(attrs={"class": "form-control"}))
    specialization = forms.CharField(max_length=120, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    joining_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}))
    address = forms.CharField(required=False, widget=forms.Textarea(attrs={"class": "form-control", "rows": 2}))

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
            password=d.get("password") or "Teacher@123",
            first_name=d["first_name"],
            last_name=d["last_name"],
            phone=d.get("phone", ""),
        )
        user.add_role(Role.Code.TEACHER)
        return Teacher.objects.create(
            user=user,
            qualification=d.get("qualification", ""),
            experience_years=d.get("experience_years") or 0,
            specialization=d.get("specialization", ""),
            joining_date=d.get("joining_date"),
            address=d.get("address", ""),
        )


class TeacherLeaveForm(forms.ModelForm):
    class Meta:
        model = TeacherLeave
        fields = ("start_date", "end_date", "reason")
        widgets = {
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "reason": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }
