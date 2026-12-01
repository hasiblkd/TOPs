from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import FormView, ListView, TemplateView
from accounts.models import Role
from academics.models import ClassSubject, Section
from audit_logs.services import log_action
from utils.rbac import RoleRequiredMixin
from .forms import TeacherCreateForm, TeacherLeaveForm
from .models import Teacher, TeacherLeave


class TeacherDashboardView(RoleRequiredMixin, TemplateView):
    allowed_roles = (Role.Code.TEACHER, Role.Code.PRINCIPAL)
    template_name = "teacher/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        teacher = getattr(self.request.user, "teacher_profile", None)
        ctx["teacher"] = teacher
        if teacher:
            assigned = ClassSubject.objects.filter(teacher=teacher).select_related("school_class", "subject")
            ctx["assigned_subjects"] = assigned
            ctx["homeroom_sections"] = Section.objects.filter(class_teacher=teacher).select_related("school_class")
            from timetable.models import TimetableEntry
            weekday = timezone.now().weekday()
            ctx["today_timetable"] = TimetableEntry.objects.filter(
                teacher=teacher, day_of_week=weekday
            ).select_related("school_class", "subject")
            from assignment.models import Assignment
            ctx["recent_assignments"] = Assignment.objects.filter(created_by=self.request.user)[:5]
            from attendance.models import AttendanceCorrection
            ctx["pending_corrections"] = AttendanceCorrection.objects.filter(
                status="PENDING"
            ).count()
        from events.models import Event
        ctx["upcoming_events"] = Event.objects.filter(start_date__gte=timezone.now().date())[:5]
        return ctx


class TeacherListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    model = Teacher
    template_name = "teacher/list.html"
    context_object_name = "teachers"
    paginate_by = 20

    def get_queryset(self):
        qs = Teacher.objects.select_related("user")
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(teacher_id__icontains=q)
                | Q(user__first_name__icontains=q)
                | Q(user__last_name__icontains=q)
                | Q(specialization__icontains=q)
            )
        return qs


class TeacherCreateView(RoleRequiredMixin, FormView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    form_class = TeacherCreateForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("teacher:list")
    extra_context = {"page_title": "Register Teacher", "cancel_url": reverse_lazy("teacher:list")}

    def form_valid(self, form):
        teacher = form.save()
        log_action("CREATE", "Teacher", teacher.id, new_value={"teacher_id": teacher.teacher_id})
        messages.success(self.request, f"Teacher registered with ID {teacher.teacher_id}.")
        return super().form_valid(form)


class TeacherClassesView(RoleRequiredMixin, TemplateView):
    allowed_roles = (Role.Code.TEACHER, Role.Code.PRINCIPAL)
    template_name = "teacher/classes.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        teacher = getattr(self.request.user, "teacher_profile", None)
        if teacher:
            ctx["assigned_subjects"] = ClassSubject.objects.filter(teacher=teacher).select_related("school_class", "subject")
            ctx["homeroom_sections"] = Section.objects.filter(class_teacher=teacher).select_related("school_class")
        else:
            ctx["assigned_subjects"] = ClassSubject.objects.select_related("school_class", "subject", "teacher__user")
            ctx["homeroom_sections"] = Section.objects.select_related("school_class", "class_teacher__user")
        return ctx


class TeacherLeaveView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.TEACHER, Role.Code.PRINCIPAL)

    def get(self, request):
        teacher = getattr(request.user, "teacher_profile", None)
        if request.user.has_role(Role.Code.PRINCIPAL):
            leaves = TeacherLeave.objects.select_related("teacher__user")
        elif teacher:
            leaves = TeacherLeave.objects.filter(teacher=teacher)
        else:
            leaves = TeacherLeave.objects.none()
        return render(
            request,
            "teacher/leaves.html",
            {"leaves": leaves, "form": TeacherLeaveForm(), "teacher": teacher},
        )

    def post(self, request):
        teacher = getattr(request.user, "teacher_profile", None)
        if not teacher:
            messages.error(request, "Teacher profile required to submit leave.")
            return redirect("teacher:leaves")
        form = TeacherLeaveForm(request.POST)
        if form.is_valid():
            leave = form.save(commit=False)
            leave.teacher = teacher
            leave.save()
            messages.success(request, "Leave request submitted.")
        return redirect("teacher:leaves")


class TeacherLeaveDecisionView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL,)

    def post(self, request, pk, decision):
        leave = get_object_or_404(TeacherLeave, pk=pk)
        if decision in ("APPROVED", "REJECTED"):
            leave.status = decision
            leave.reviewed_by = request.user
            leave.save(update_fields=["status", "reviewed_by", "updated_at"])
            messages.success(request, f"Leave request {decision.lower()}.")
        return redirect("teacher:leaves")
