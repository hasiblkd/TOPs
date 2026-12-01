from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView
from accounts.models import Role
from utils.rbac import RoleRequiredMixin
from .models import AdmissionApplication


class AdmissionForm(forms.ModelForm):
    class Meta:
        model = AdmissionApplication
        fields = ("applicant_name", "applicant_email", "phone", "applying_class", "guardian_name", "document", "notes")
        widgets = {
            "applicant_name": forms.TextInput(attrs={"class": "form-control"}),
            "applicant_email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "applying_class": forms.Select(attrs={"class": "form-select"}),
            "guardian_name": forms.TextInput(attrs={"class": "form-control"}),
            "document": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }


class AdmissionListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    model = AdmissionApplication
    template_name = "admissions/list.html"
    context_object_name = "applications"


class AdmissionApplyView(CreateView):
    """Public or staff-assisted online admission application form."""
    model = AdmissionApplication
    form_class = AdmissionForm
    template_name = "admissions/apply.html"
    success_url = reverse_lazy("admissions:apply")

    def form_valid(self, form):
        resp = super().form_valid(form)
        messages.success(
            self.request,
            f"Application submitted! Your tracking number is {self.object.application_number}.",
        )
        return resp


class AdmissionDecisionView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)

    def post(self, request, pk, status):
        app = get_object_or_404(AdmissionApplication, pk=pk)
        if status in ("VERIFIED", "APPROVED", "REJECTED"):
            app.status = status
            app.reviewed_by = request.user
            app.save(update_fields=["status", "reviewed_by", "updated_at"])
            messages.success(request, f"Application {app.application_number} marked {status}.")
        return redirect("admissions:list")
