import json
from django.db.models import Avg, Count, Q
from django.http import JsonResponse
from django.views import View
from django.views.generic import TemplateView
from accounts.models import Role
from attendance.models import Attendance
from examination.models import Marks
from student.models import Student
from utils.rbac import RoleRequiredMixin


class PerformanceAnalyticsView(RoleRequiredMixin, TemplateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STUDENT, Role.Code.PARENT)
    template_name = "analytics/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        student = None
        if user.has_role(Role.Code.STUDENT) and hasattr(user, "student_profile"):
            student = user.student_profile
        elif user.has_role(Role.Code.PARENT) and hasattr(user, "parent_profile"):
            sid = self.request.GET.get("student_id")
            links = user.parent_profile.student_links.filter(is_verified=True).select_related("student")
            link = links.filter(student_id=sid).first() if sid else links.first()
            student = link.student if link else None
        else:
            sid = self.request.GET.get("student_id")
            student = Student.objects.filter(pk=sid).first() if sid else Student.objects.first()

        ctx["selected_student"] = student
        ctx["students"] = Student.objects.select_related("user")[:50] if user.has_any_role((Role.Code.PRINCIPAL, Role.Code.TEACHER)) else []

        subject_avgs = []
        weak_subjects = []
        strong_subjects = []
        att_pct = 0
        if student:
            marks_qs = Marks.objects.filter(student=student).select_related("exam_subject__subject", "exam_subject__examination")
            by_sub = list(
                marks_qs.values("exam_subject__subject__name")
                .annotate(avg_marks=Avg("marks_obtained"))
                .order_by("-avg_marks")
            )
            subject_avgs = by_sub
            strong_subjects = [s for s in by_sub if (s["avg_marks"] or 0) >= 75]
            weak_subjects = [s for s in by_sub if (s["avg_marks"] or 0) < 50]

            total_att = Attendance.objects.filter(student=student).count()
            present_att = Attendance.objects.filter(student=student, status__in=["PRESENT", "LATE"]).count()
            att_pct = round((present_att / total_att) * 100, 1) if total_att else 0

        ctx["subject_avgs"] = subject_avgs
        ctx["strong_subjects"] = strong_subjects
        ctx["weak_subjects"] = weak_subjects
        ctx["attendance_pct"] = att_pct
        ctx["chart_json"] = json.dumps({
            "labels": [s["exam_subject__subject__name"] for s in subject_avgs] or ["No Data"],
            "scores": [round(float(s["avg_marks"] or 0), 1) for s in subject_avgs] or [0],
            "attendance_pct": att_pct,
        })
        return ctx


class AnalyticsSummaryAPIView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STUDENT, Role.Code.PARENT)

    def get(self, request):
        top_students = list(
            Marks.objects.values("student__student_id", "student__user__first_name", "student__user__last_name")
            .annotate(avg_score=Avg("marks_obtained"))
            .order_by("-avg_score")[:5]
        )
        return JsonResponse({"top_students": top_students})
