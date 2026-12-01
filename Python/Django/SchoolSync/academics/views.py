from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView
from accounts.models import Role
from utils.rbac import RoleRequiredMixin
from .forms import (
    AcademicSessionForm,
    ClassSubjectForm,
    GradingRuleForm,
    SchoolClassForm,
    SectionForm,
    StudyMaterialForm,
    SubjectForm,
)
from .models import AcademicSession, ClassSubject, GradingRule, SchoolClass, Section, StudyMaterial, Subject


class AcademicsOverviewView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STAFF)
    model = SchoolClass
    template_name = "academics/overview.html"
    context_object_name = "classes"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["sessions"] = AcademicSession.objects.all()
        ctx["sections"] = Section.objects.select_related("school_class", "class_teacher__user").all()
        ctx["subjects"] = Subject.objects.all()
        ctx["class_subjects"] = ClassSubject.objects.select_related("school_class", "subject", "teacher__user").all()
        ctx["grading_rules"] = GradingRule.objects.all()
        return ctx


class SessionCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    model = AcademicSession
    form_class = AcademicSessionForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("academics:overview")
    extra_context = {"page_title": "Add Academic Session", "cancel_url": reverse_lazy("academics:overview")}


class ClassCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    model = SchoolClass
    form_class = SchoolClassForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("academics:overview")
    extra_context = {"page_title": "Add Class", "cancel_url": reverse_lazy("academics:overview")}


class SectionCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    model = Section
    form_class = SectionForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("academics:overview")
    extra_context = {"page_title": "Add Section", "cancel_url": reverse_lazy("academics:overview")}


class SubjectCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    model = Subject
    form_class = SubjectForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("academics:overview")
    extra_context = {"page_title": "Add Subject", "cancel_url": reverse_lazy("academics:overview")}


class ClassSubjectCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    model = ClassSubject
    form_class = ClassSubjectForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("academics:overview")
    extra_context = {"page_title": "Assign Subject & Teacher to Class", "cancel_url": reverse_lazy("academics:overview")}


class GradingRuleCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    model = GradingRule
    form_class = GradingRuleForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("academics:overview")
    extra_context = {"page_title": "Add Grading Rule", "cancel_url": reverse_lazy("academics:overview")}


class StudyMaterialListView(LoginRequiredMixin, ListView):
    model = StudyMaterial
    template_name = "academics/materials_list.html"
    context_object_name = "materials"
    paginate_by = 20

    def get_queryset(self):
        qs = StudyMaterial.objects.select_related("school_class", "subject", "uploaded_by")
        user = self.request.user
        if user.has_role(Role.Code.STUDENT) and hasattr(user, "student_profile") and user.student_profile.school_class:
            qs = qs.filter(school_class=user.student_profile.school_class)
        q = self.request.GET.get("q", "").strip()
        subject_id = self.request.GET.get("subject", "").strip()
        material_type = self.request.GET.get("type", "").strip()
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        if subject_id:
            qs = qs.filter(subject_id=subject_id)
        if material_type:
            qs = qs.filter(material_type=material_type)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["subjects"] = Subject.objects.all()
        ctx["types"] = StudyMaterial.MaterialType.choices
        return ctx


class StudyMaterialCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER)
    model = StudyMaterial
    form_class = StudyMaterialForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("academics:materials")
    extra_context = {"page_title": "Upload Study Material", "cancel_url": reverse_lazy("academics:materials")}

    def form_valid(self, form):
        form.instance.uploaded_by = self.request.user
        messages.success(self.request, "Study material uploaded.")
        return super().form_valid(form)
