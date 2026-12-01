from datetime import date as dt_date
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View
from django.views.generic import ListView
from accounts.models import Role
from academics.models import SchoolClass, Subject
from audit_logs.services import log_action
from student.models import Student
from utils.rbac import RoleRequiredMixin
from .models import Attendance, AttendanceCorrection
from .services import frequent_absentees, mark_student_attendance


class AttendanceListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STUDENT, Role.Code.PARENT, Role.Code.STAFF)
    model = Attendance
    template_name = "attendance/list.html"
    context_object_name = "records"
    paginate_by = 30

    def get_queryset(self):
        qs = Attendance.objects.select_related("student__user", "school_class", "subject")
        user = self.request.user
        if user.has_role(Role.Code.STUDENT) and not user.has_any_role((Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STAFF)):
            qs = qs.filter(student__user=user)
        elif user.has_role(Role.Code.PARENT) and not user.has_any_role((Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STAFF)):
            qs = qs.filter(student__parent_links__parent__user=user, student__parent_links__is_verified=True)

        class_id = self.request.GET.get("class_id", "").strip()
        date_val = self.request.GET.get("date", "").strip()
        if class_id:
            qs = qs.filter(school_class_id=class_id)
        if date_val:
            qs = qs.filter(date=date_val)
        return qs.distinct()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["classes"] = SchoolClass.objects.all()
        ctx["frequent_absentees"] = frequent_absentees()[:10]
        return ctx


class BulkAttendanceView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER)
    template_name = "attendance/mark.html"

    def get(self, request):
        class_id = request.GET.get("class_id")
        subject_id = request.GET.get("subject_id") or None
        date_str = request.GET.get("date") or timezone.now().date().strftime("%Y-%m-%d")
        classes = SchoolClass.objects.all()
        subjects = Subject.objects.all()
        students = Student.objects.filter(school_class_id=class_id, status="ACTIVE").select_related("user") if class_id else Student.objects.none()
        return render(
            request,
            self.template_name,
            {
                "classes": classes,
                "subjects": subjects,
                "students": students,
                "selected_class_id": class_id,
                "selected_subject_id": subject_id,
                "selected_date": date_str,
            },
        )

    def post(self, request):
        class_id = request.POST.get("class_id")
        subject_id = request.POST.get("subject_id") or None
        date_str = request.POST.get("date") or timezone.now().date().strftime("%Y-%m-%d")
        att_date = dt_date.fromisoformat(date_str)
        subject = Subject.objects.filter(pk=subject_id).first() if subject_id else None
        students = Student.objects.filter(school_class_id=class_id, status="ACTIVE").select_related("user")
        count = 0
        for s in students:
            status_val = request.POST.get(f"status_{s.id}")
            remarks = request.POST.get(f"remarks_{s.id}", "")
            if status_val in ("PRESENT", "ABSENT", "LATE"):
                mark_student_attendance(
                    student=s,
                    date=att_date,
                    status=status_val,
                    marked_by=request.user,
                    subject=subject,
                    remarks=remarks,
                )
                count += 1
        messages.success(request, f"Saved attendance for {count} students on {date_str}.")
        return redirect(f"/attendance/?class_id={class_id}&date={date_str}")


class AttendanceCorrectionView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STUDENT, Role.Code.PARENT)

    def get(self, request):
        qs = AttendanceCorrection.objects.select_related("attendance__student__user", "requested_by")
        user = request.user
        if not user.has_any_role((Role.Code.PRINCIPAL, Role.Code.TEACHER)):
            qs = qs.filter(requested_by=user)
        records = Attendance.objects.filter(student__user=user)[:20] if user.has_role(Role.Code.STUDENT) else (
            Attendance.objects.filter(student__parent_links__parent__user=user)[:20]
            if user.has_role(Role.Code.PARENT) else Attendance.objects.none()
        )
        return render(
            request,
            "attendance/corrections.html",
            {"corrections": qs, "my_records": records, "statuses": Attendance.Status.choices},
        )

    def post(self, request):
        att_id = request.POST.get("attendance_id")
        req_status = request.POST.get("requested_status")
        reason = request.POST.get("reason", "").strip()
        att = get_object_or_404(Attendance, pk=att_id)
        if req_status in ("PRESENT", "ABSENT", "LATE") and reason:
            AttendanceCorrection.objects.create(
                attendance=att,
                requested_by=request.user,
                requested_status=req_status,
                reason=reason,
            )
            messages.success(request, "Attendance correction request submitted.")
        return redirect("attendance:corrections")


class AttendanceCorrectionDecisionView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER)

    def post(self, request, pk, action):
        corr = get_object_or_404(AttendanceCorrection, pk=pk)
        if action == "teacher_approve" and request.user.has_any_role((Role.Code.TEACHER, Role.Code.PRINCIPAL)):
            corr.status = AttendanceCorrection.ApprovalStatus.TEACHER_APPROVED
            corr.teacher_reviewed_by = request.user
            corr.save(update_fields=["status", "teacher_reviewed_by", "updated_at"])
            messages.success(request, "Recommended for principal approval.")
        elif action == "principal_approve" and request.user.has_role(Role.Code.PRINCIPAL):
            old_status = corr.attendance.status
            corr.status = AttendanceCorrection.ApprovalStatus.APPROVED
            corr.principal_approved_by = request.user
            corr.save(update_fields=["status", "principal_approved_by", "updated_at"])
            corr.attendance.status = corr.requested_status
            corr.attendance.save(update_fields=["status", "updated_at"])
            log_action(
                "APPROVE_ATTENDANCE_CORRECTION",
                "Attendance",
                corr.attendance.id,
                old_value=old_status,
                new_value=corr.requested_status,
            )
            messages.success(request, "Attendance correction approved and record updated.")
        elif action == "reject":
            corr.status = AttendanceCorrection.ApprovalStatus.REJECTED
            corr.save(update_fields=["status", "updated_at"])
            messages.info(request, "Correction request rejected.")
        return redirect("attendance:corrections")
