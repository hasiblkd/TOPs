from django import forms
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView
from accounts.models import Role
from utils.export import simple_pdf_response
from utils.rbac import RoleRequiredMixin
from .models import Certificate


class CertificateForm(forms.ModelForm):
    class Meta:
        model = Certificate
        fields = ("student", "certificate_type", "remarks")
        widgets = {
            "student": forms.Select(attrs={"class": "form-select"}),
            "certificate_type": forms.Select(attrs={"class": "form-select"}),
            "remarks": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }


class CertificateListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF, Role.Code.STUDENT, Role.Code.PARENT)
    model = Certificate
    template_name = "certificates/list.html"
    context_object_name = "certificates"

    def get_queryset(self):
        qs = Certificate.objects.select_related("student__user", "issued_by")
        user = self.request.user
        if user.has_role(Role.Code.STUDENT) and not user.has_any_role((Role.Code.PRINCIPAL, Role.Code.STAFF)):
            return qs.filter(student__user=user)
        if user.has_role(Role.Code.PARENT) and not user.has_any_role((Role.Code.PRINCIPAL, Role.Code.STAFF)):
            return qs.filter(student__parent_links__parent__user=user, student__parent_links__is_verified=True).distinct()
        return qs


class CertificateCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    model = Certificate
    form_class = CertificateForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("certificates:list")
    extra_context = {"page_title": "Issue Certificate", "cancel_url": reverse_lazy("certificates:list")}

    def form_valid(self, form):
        form.instance.issued_by = self.request.user
        return super().form_valid(form)


class CertificatePDFView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF, Role.Code.STUDENT, Role.Code.PARENT)

    def get(self, request, pk):
        cert = get_object_or_404(Certificate.objects.select_related("student__user", "student__school_class"), pk=pk)
        lines = [
            f"Certificate Number: {cert.certificate_number}",
            f"Type: {cert.get_certificate_type_display()}",
            f"Issued Date: {cert.issued_date.strftime('%Y-%m-%d')}",
            "",
            f"This is to certify that {cert.student.user.get_full_name()} (Student ID: {cert.student.student_id})",
            f"Admission Number: {cert.student.admission_number}",
            f"Class: {cert.student.school_class.name if cert.student.school_class else '-'}",
            "",
            f"Remarks: {cert.remarks or 'Good conduct and academic standing.'}",
        ]
        return simple_pdf_response(f"{cert.certificate_number}.pdf", cert.get_certificate_type_display(), lines)
