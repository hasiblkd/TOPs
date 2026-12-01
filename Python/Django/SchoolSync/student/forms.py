from django import forms
from django.db import transaction
from accounts.models import Role, User
from academics.models import SchoolClass, Section
from .models import Student


class StudentCreateForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={"class": "form-control"}))
    first_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "form-control"}))
    last_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "form-control"}))
    phone = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Default: Student@123"}),
    )
    school_class = forms.ModelChoiceField(
        queryset=SchoolClass.objects.all(),
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    section = forms.ModelChoiceField(
        queryset=Section.objects.all(),
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    roll_number = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    date_of_birth = forms.DateField(required=False, widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}))
    gender = forms.ChoiceField(
        choices=[("", "---"), ("MALE", "Male"), ("FEMALE", "Female"), ("OTHER", "Other")],
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    blood_group = forms.CharField(max_length=10, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    address = forms.CharField(required=False, widget=forms.Textarea(attrs={"class": "form-control", "rows": 2}))
    emergency_contact_name = forms.CharField(max_length=120, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    emergency_contact_phone = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))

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
            password=d.get("password") or "Student@123",
            first_name=d["first_name"],
            last_name=d["last_name"],
            phone=d.get("phone", ""),
        )
        user.add_role(Role.Code.STUDENT)
        return Student.objects.create(
            user=user,
            school_class=d.get("school_class"),
            section=d.get("section"),
            roll_number=d.get("roll_number", ""),
            date_of_birth=d.get("date_of_birth"),
            gender=d.get("gender", ""),
            blood_group=d.get("blood_group", ""),
            address=d.get("address", ""),
            emergency_contact_name=d.get("emergency_contact_name", ""),
            emergency_contact_phone=d.get("emergency_contact_phone", ""),
        )


class StudentUpdateForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = (
            "school_class",
            "section",
            "roll_number",
            "date_of_birth",
            "gender",
            "blood_group",
            "address",
            "photo",
            "document",
            "emergency_contact_name",
            "emergency_contact_phone",
            "status",
        )
        widgets = {
            "school_class": forms.Select(attrs={"class": "form-select"}),
            "section": forms.Select(attrs={"class": "form-select"}),
            "roll_number": forms.TextInput(attrs={"class": "form-control"}),
            "date_of_birth": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "gender": forms.Select(attrs={"class": "form-select"}),
            "blood_group": forms.TextInput(attrs={"class": "form-control"}),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "photo": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "document": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "emergency_contact_name": forms.TextInput(attrs={"class": "form-control"}),
            "emergency_contact_phone": forms.TextInput(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
        }
