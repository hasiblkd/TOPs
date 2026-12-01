from django import forms
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView
from accounts.models import Role
from utils.rbac import RoleRequiredMixin
from .models import DisciplineRecord


class DisciplineForm(forms.ModelForm):
    class Meta:
        model = DisciplineRecord
        fields = ("student", "record_type", "title", "remarks", "action_taken", "notify_parent")
        widgets = {
            "student": forms.Select(attrs={"class": "form-select"}),
            "record_type": forms.Select(attrs={"class": "form-select"}),
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "remarks": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "action_taken": forms.TextInput(attrs={"class": "form-control"}),
            "notify_parent": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class DisciplineListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STUDENT, Role.Code.PARENT)
    model = DisciplineRecord
    template_name = "discipline/list.html"
    context_object_name = "records"

    def get_queryset(self):
        qs = DisciplineRecord.objects.select_related("student__user", "recorded_by")
        user = self.request.user
        if user.has_role(Role.Code.STUDENT) and not user.has_any_role((Role.Code.PRINCIPAL, Role.Code.TEACHER)):
            return qs.filter(student__user=user)
        if user.has_role(Role.Code.PARENT) and not user.has_any_role((Role.Code.PRINCIPAL, Role.Code.TEACHER)):
            return qs.filter(student__parent_links__parent__user=user, student__parent_links__is_verified=True).distinct()
        return qs


class DisciplineCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER)
    model = DisciplineRecord
    form_class = DisciplineForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("discipline:list")
    extra_context = {"page_title": "Add Discipline / Achievement Record", "cancel_url": reverse_lazy("discipline:list")}

    def form_valid(self, form):
        form.instance.recorded_by = self.request.user
        return super().form_valid(form)
