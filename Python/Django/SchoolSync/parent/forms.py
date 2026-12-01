from django import forms
from django.db import transaction
from accounts.models import Role, User
from student.models import Student
from .models import Parent, ParentStudent


class ParentCreateForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={"class": "form-control"}))
    first_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "form-control"}))
    last_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "form-control"}))
    phone = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    alternate_phone = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Default: Parent@123"}),
    )
    occupation = forms.CharField(max_length=120, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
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
            password=d.get("password") or "Parent@123",
            first_name=d["first_name"],
            last_name=d["last_name"],
            phone=d.get("phone", ""),
        )
        user.add_role(Role.Code.PARENT)
        return Parent.objects.create(
            user=user,
            occupation=d.get("occupation", ""),
            alternate_phone=d.get("alternate_phone", ""),
            address=d.get("address", ""),
        )


class ParentStudentLinkForm(forms.ModelForm):
    class Meta:
        model = ParentStudent
        fields = ("parent", "student", "relationship_type", "is_primary", "is_verified")
        widgets = {
            "parent": forms.Select(attrs={"class": "form-select"}),
            "student": forms.Select(attrs={"class": "form-select"}),
            "relationship_type": forms.Select(attrs={"class": "form-select"}),
            "is_primary": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_verified": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
