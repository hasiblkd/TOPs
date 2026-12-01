from django import forms
from accounts.models import Role, User
from .models import SchoolSetting


class SchoolSettingForm(forms.ModelForm):
    class Meta:
        model = SchoolSetting
        fields = (
            "school_name",
            "tagline",
            "address",
            "contact_email",
            "contact_phone",
            "default_ai_daily_limit",
            "whatsapp_notifications_enabled",
            "logo",
        )
        widgets = {
            "school_name": forms.TextInput(attrs={"class": "form-control"}),
            "tagline": forms.TextInput(attrs={"class": "form-control"}),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "contact_email": forms.EmailInput(attrs={"class": "form-control"}),
            "contact_phone": forms.TextInput(attrs={"class": "form-control"}),
            "default_ai_daily_limit": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
            "whatsapp_notifications_enabled": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "logo": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }


class UserRoleAssignForm(forms.Form):
    user = forms.ModelChoiceField(queryset=User.objects.all(), widget=forms.Select(attrs={"class": "form-select"}))
    roles = forms.ModelMultipleChoiceField(
        queryset=Role.objects.all(),
        widget=forms.CheckboxSelectMultiple(),
        required=False,
    )
