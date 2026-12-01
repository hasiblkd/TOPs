from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, TemplateView
from accounts.models import Role
from student.models import Student
from utils.rbac import RoleRequiredMixin
from .models import Complaint


class ComplaintForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ("category", "subject", "description")
        widgets = {
            "category": forms.Select(attrs={"class": "form-select"}),
            "subject": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }


class ComplaintListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STUDENT, Role.Code.PARENT, Role.Code.STAFF)
    model = Complaint
    template_name = "complaints/list.html"
    context_object_name = "complaints"

    def get_queryset(self):
        qs = Complaint.objects.select_related("submitted_by", "resolved_by")
        if not self.request.user.has_any_role((Role.Code.PRINCIPAL, Role.Code.STAFF)):
            return qs.filter(submitted_by=self.request.user)
        return qs


class ComplaintCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STUDENT, Role.Code.PARENT, Role.Code.STAFF)
    model = Complaint
    form_class = ComplaintForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("complaints:list")
    extra_context = {"page_title": "Submit Complaint / Feedback", "cancel_url": reverse_lazy("complaints:list")}

    def form_valid(self, form):
        form.instance.submitted_by = self.request.user
        return super().form_valid(form)


class ComplaintResolveView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)

    def post(self, request, pk):
        c = get_object_or_404(Complaint, pk=pk)
        c.status = request.POST.get("status", Complaint.Status.RESOLVED)
        c.resolution_notes = request.POST.get("resolution_notes", c.resolution_notes)
        c.resolved_by = request.user
        c.save(update_fields=["status", "resolution_notes", "resolved_by", "updated_at"])
        messages.success(request, "Complaint status updated.")
        return redirect("complaints:list")


class EmergencyContactsView(RoleRequiredMixin, TemplateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STAFF)
    template_name = "complaints/emergency_contacts.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["students"] = Student.objects.select_related("user", "school_class").prefetch_related("parent_links__parent__user")
        return ctx
