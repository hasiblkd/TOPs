import json
from datetime import timedelta
from django.contrib import messages
from django.db.models import Avg, Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, TemplateView, UpdateView
from accounts.models import Role, User
from academics.models import SchoolClass
from audit_logs.services import log_action
from parent.models import Parent
from staff.models import Staff
from student.models import Student
from teacher.models import Teacher
from utils.export import csv_response, excel_response, simple_pdf_response
from utils.rbac import RoleRequiredMixin
from .forms import SchoolSettingForm
from .models import SchoolSetting


class PrincipalDashboardView(RoleRequiredMixin, TemplateView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    template_name = "principal/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        today = timezone.now().date()
        from admissions.models import AdmissionApplication
        from attendance.models import Attendance
        from examination.models import Marks
        from fees.models import FeePayment, FeeStructure
        from notifications.models import Announcement

        total_students = Student.objects.filter(status__in=["ACTIVE", "PROMOTED"]).count()
        present_today = Attendance.objects.filter(date=today, status__in=["PRESENT", "LATE"]).count()
        absent_today = Attendance.objects.filter(date=today, status="ABSENT").count()
        collected = FeePayment.objects.filter(status="PAID").aggregate(t=Sum("amount_paid"))["t"] or 0
        expected_per_class = FeeStructure.objects.values("school_class").annotate(total=Sum("amount"))
        total_expected = sum(
            (row["total"] or 0) * Student.objects.filter(school_class_id=row["school_class"], status="ACTIVE").count()
            for row in expected_per_class
        )
        pending_fees = max(0, total_expected - collected)

        ctx["kpis"] = {
            "total_students": total_students,
            "total_teachers": Teacher.objects.count(),
            "total_parents": Parent.objects.count(),
            "total_staff": Staff.objects.count(),
            "total_classes": SchoolClass.objects.count(),
            "present_students": present_today,
            "absent_students": absent_today,
            "fees_collected": collected,
            "pending_fees": pending_fees,
        }

        # Chart 1: Last 7 days attendance trend
        att_labels, att_present, att_absent = [], [], []
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            att_labels.append(d.strftime("%b %d"))
            att_present.append(Attendance.objects.filter(date=d, status__in=["PRESENT", "LATE"]).count())
            att_absent.append(Attendance.objects.filter(date=d, status="ABSENT").count())

        # Chart 2: Student distribution by class
        class_dist = list(SchoolClass.objects.annotate(cnt=Count("students")).values("name", "cnt"))

        # Chart 3: Exam average by subject
        exam_dist = list(
            Marks.objects.values("exam_subject__subject__name")
            .annotate(avg_score=Avg("marks_obtained"))
            .order_by("exam_subject__subject__name")[:8]
        )

        # Chart 4: Fee payment status totals
        paid_sum = float(collected)
        pending_sum = float(pending_fees)

        # Chart 5: Admission statuses
        adm_counts = list(AdmissionApplication.objects.values("status").annotate(cnt=Count("id")))

        ctx["charts_json"] = json.dumps({
            "attendance": {"labels": att_labels, "present": att_present, "absent": att_absent},
            "distribution": {
                "labels": [c["name"] for c in class_dist] or ["No Classes"],
                "counts": [c["cnt"] for c in class_dist] or [0],
            },
            "exams": {
                "labels": [e["exam_subject__subject__name"] for e in exam_dist] or ["No Exams"],
                "scores": [round(float(e["avg_score"] or 0), 1) for e in exam_dist] or [0],
            },
            "fees": {"paid": paid_sum, "pending": pending_sum},
            "admissions": {
                "labels": [a["status"] for a in adm_counts] or ["PENDING"],
                "counts": [a["cnt"] for a in adm_counts] or [0],
            },
        })
        ctx["announcements"] = Announcement.objects.all()[:5]
        return ctx


class UserManagementView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    model = User
    template_name = "principal/users.html"
    context_object_name = "users_list"
    paginate_by = 25

    def get_queryset(self):
        qs = User.objects.prefetch_related("roles")
        q = self.request.GET.get("q", "").strip()
        role = self.request.GET.get("role", "").strip()
        if q:
            qs = qs.filter(Q(email__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
        if role:
            qs = qs.filter(roles__code=role)
        return qs.distinct()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["all_roles"] = Role.objects.all()
        return ctx


class UserToggleActiveView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL,)

    def post(self, request, pk):
        target = get_object_or_404(User, pk=pk)
        if target == request.user:
            messages.error(request, "You cannot deactivate your own account.")
            return redirect("principal:users")
        old_val = target.is_active
        target.is_active = not target.is_active
        target.save(update_fields=["is_active"])
        log_action("TOGGLE_ACTIVE", "User", target.id, old_value=old_val, new_value=target.is_active)
        messages.success(request, f"User {target.email} is now {'active' if target.is_active else 'inactive'}.")
        return redirect("principal:users")


class SchoolSettingUpdateView(RoleRequiredMixin, UpdateView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    model = SchoolSetting
    form_class = SchoolSettingForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("principal:settings")
    extra_context = {"page_title": "School Settings", "cancel_url": reverse_lazy("principal:dashboard")}

    def get_object(self, queryset=None):
        obj, _ = SchoolSetting.objects.get_or_create(pk=1)
        return obj

    def form_valid(self, form):
        messages.success(self.request, "School settings saved.")
        return super().form_valid(form)


class CentralReportsView(RoleRequiredMixin, TemplateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    template_name = "principal/reports.html"


class ExportReportView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STAFF)

    def get(self, request, report_type, fmt):
        if report_type == "students":
            headers = ["Student ID", "Admission No", "Name", "Email", "Class", "Section", "Status"]
            rows = [
                [
                    s.student_id,
                    s.admission_number,
                    s.user.get_full_name(),
                    s.user.email,
                    s.school_class.name if s.school_class else "",
                    s.section.name if s.section else "",
                    s.status,
                ]
                for s in Student.objects.select_related("user", "school_class", "section")
            ]
            title = "Students Report"
        elif report_type == "fees":
            from fees.models import FeePayment
            headers = ["Receipt", "Student ID", "Student", "Structure", "Amount", "Status", "Date"]
            rows = [
                [
                    p.receipt_number,
                    p.student.student_id,
                    p.student.user.get_full_name(),
                    p.fee_structure.title,
                    str(p.amount_paid),
                    p.status,
                    p.payment_date.strftime("%Y-%m-%d"),
                ]
                for p in FeePayment.objects.select_related("student__user", "fee_structure")
            ]
            title = "Fees Report"
        else:
            from attendance.models import Attendance
            headers = ["Date", "Student ID", "Student", "Class", "Status", "Remarks"]
            rows = [
                [
                    a.date.strftime("%Y-%m-%d"),
                    a.student.student_id,
                    a.student.user.get_full_name(),
                    a.school_class.name if a.school_class else "",
                    a.status,
                    a.remarks,
                ]
                for a in Attendance.objects.select_related("student__user", "school_class")[:500]
            ]
            title = "Attendance Report"

        if fmt == "xlsx":
            return excel_response(f"{report_type}_report.xlsx", title, headers, rows)
        if fmt == "pdf":
            lines = [" | ".join(headers)] + [" | ".join(map(str, r)) for r in rows[:60]]
            return simple_pdf_response(f"{report_type}_report.pdf", title, lines)
        return csv_response(f"{report_type}_report.csv", headers, rows)
