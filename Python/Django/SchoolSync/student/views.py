from django.contrib import messages
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import DetailView, FormView, ListView, TemplateView, UpdateView
from accounts.models import Role
from academics.models import SchoolClass, StudyMaterial
from audit_logs.services import log_action
from utils.rbac import RoleRequiredMixin
from .forms import StudentCreateForm, StudentUpdateForm
from .models import Student, StudentAcademicHistory


class StudentDashboardView(RoleRequiredMixin, TemplateView):
    allowed_roles = (Role.Code.STUDENT, Role.Code.PRINCIPAL)
    template_name = "student/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        student = getattr(self.request.user, "student_profile", None)
        ctx["student"] = student
        ctx["attendance_pct"] = 0
        ctx["present_days"] = 0
        ctx["absent_days"] = 0
        ctx["recent_marks"] = []
        ctx["pending_assignments"] = []
        ctx["upcoming_exams"] = []
        ctx["today_timetable"] = []
        ctx["fee_pending"] = 0
        ctx["fee_paid"] = 0
        ctx["study_materials"] = []
        ctx["subject_chart_labels"] = []
        ctx["subject_chart_scores"] = []

        if student:
            from attendance.models import Attendance
            from assignment.models import Assignment, AssignmentSubmission
            from examination.models import ExamSubject, Marks
            from fees.models import FeePayment, FeeStructure
            from timetable.models import TimetableEntry

            att_qs = Attendance.objects.filter(student=student)
            total_att = att_qs.count()
            present = att_qs.filter(status__in=["PRESENT", "LATE"]).count()
            ctx["present_days"] = present
            ctx["absent_days"] = att_qs.filter(status="ABSENT").count()
            ctx["attendance_pct"] = round((present / total_att) * 100, 1) if total_att else 0

            marks = list(
                Marks.objects.filter(student=student)
                .select_related("exam_subject__subject", "exam_subject__examination")
                .order_by("-created_at")[:8]
            )
            ctx["recent_marks"] = marks
            ctx["subject_chart_labels"] = [m.exam_subject.subject.name for m in marks]
            ctx["subject_chart_scores"] = [float(m.percentage) for m in marks]

            if student.school_class:
                submitted_ids = AssignmentSubmission.objects.filter(student=student).values_list("assignment_id", flat=True)
                ctx["pending_assignments"] = Assignment.objects.filter(
                    school_class=student.school_class
                ).exclude(id__in=submitted_ids)[:5]
                ctx["upcoming_exams"] = ExamSubject.objects.filter(
                    examination__school_class=student.school_class,
                    exam_date__gte=timezone.now().date(),
                ).select_related("examination", "subject")[:5]
                ctx["today_timetable"] = TimetableEntry.objects.filter(
                    school_class=student.school_class,
                    day_of_week=timezone.now().weekday(),
                ).select_related("subject", "teacher__user")
                ctx["study_materials"] = StudyMaterial.objects.filter(
                    school_class=student.school_class
                ).select_related("subject")[:5]

                total_due = (
                    FeeStructure.objects.filter(school_class=student.school_class)
                    .aggregate(total=Sum("amount"))["total"]
                    or 0
                )
            else:
                total_due = 0

            paid = (
                FeePayment.objects.filter(student=student, status="PAID")
                .aggregate(total=Sum("amount_paid"))["total"]
                or 0
            )
            ctx["fee_paid"] = paid
            ctx["fee_pending"] = max(0, total_due - paid)

        return ctx


class StudentListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STAFF)
    model = Student
    template_name = "student/list.html"
    context_object_name = "students"
    paginate_by = 20

    def get_queryset(self):
        qs = Student.objects.select_related("user", "school_class", "section")
        q = self.request.GET.get("q", "").strip()
        class_id = self.request.GET.get("class_id", "").strip()
        if q:
            qs = qs.filter(
                Q(student_id__icontains=q)
                | Q(admission_number__icontains=q)
                | Q(user__first_name__icontains=q)
                | Q(user__last_name__icontains=q)
            )
        if class_id:
            qs = qs.filter(school_class_id=class_id)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["classes"] = SchoolClass.objects.all()
        return ctx


class StudentCreateView(RoleRequiredMixin, FormView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    form_class = StudentCreateForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("student:list")
    extra_context = {"page_title": "Register Student", "cancel_url": reverse_lazy("student:list")}

    def form_valid(self, form):
        student = form.save()
        log_action("CREATE", "Student", student.id, new_value={"student_id": student.student_id})
        messages.success(self.request, f"Student registered: {student.student_id} ({student.admission_number}).")
        return super().form_valid(form)


class StudentDetailView(RoleRequiredMixin, DetailView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STAFF, Role.Code.STUDENT, Role.Code.PARENT)
    model = Student
    template_name = "student/detail.html"
    context_object_name = "student"

    def get_queryset(self):
        qs = Student.objects.select_related("user", "school_class", "section")
        user = self.request.user
        if user.has_role(Role.Code.STUDENT) and not user.has_any_role((Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STAFF)):
            return qs.filter(user=user)
        if user.has_role(Role.Code.PARENT) and not user.has_any_role((Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STAFF)):
            return qs.filter(parent_links__parent__user=user)
        return qs


class StudentUpdateView(RoleRequiredMixin, UpdateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    model = Student
    form_class = StudentUpdateForm
    template_name = "components/generic_form.html"
    extra_context = {"page_title": "Update Student", "cancel_url": reverse_lazy("student:list")}

    def get_success_url(self):
        return reverse_lazy("student:detail", kwargs={"pk": self.object.pk})

    def form_valid(self, form):
        old_class = str(self.get_object().school_class)
        resp = super().form_valid(form)
        log_action("UPDATE", "Student", self.object.id, old_value=old_class, new_value=str(self.object.school_class))
        messages.success(self.request, "Student details updated.")
        return resp


class StudentPromoteView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL,)

    def post(self, request, pk):
        student = get_object_or_404(Student, pk=pk)
        next_class_id = request.POST.get("next_class_id")
        if student.school_class:
            StudentAcademicHistory.objects.create(
                student=student,
                academic_session=student.school_class.academic_session,
                school_class=student.school_class,
                section=student.section,
                roll_number=student.roll_number,
                remarks="Promoted",
            )
        if next_class_id:
            next_class = get_object_or_404(SchoolClass, pk=next_class_id)
            old_name = str(student.school_class)
            student.school_class = next_class
            student.section = None
            student.status = Student.Status.PROMOTED
            student.save(update_fields=["school_class", "section", "status", "updated_at"])
            log_action("PROMOTE", "Student", student.id, old_value=old_name, new_value=str(next_class))
            messages.success(request, f"{student.student_id} promoted to {next_class.name}.")
        return redirect("student:detail", pk=student.pk)
