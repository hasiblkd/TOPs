from django.contrib import messages
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import FormView, ListView, TemplateView
from accounts.models import Role
from audit_logs.services import log_action
from utils.rbac import RoleRequiredMixin
from .forms import ParentCreateForm, ParentStudentLinkForm
from .models import Parent, ParentStudent


class ParentDashboardView(RoleRequiredMixin, TemplateView):
    allowed_roles = (Role.Code.PARENT, Role.Code.PRINCIPAL)
    template_name = "parent/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        parent = getattr(self.request.user, "parent_profile", None)
        ctx["parent"] = parent
        links = []
        selected_student = None
        if parent:
            links = list(
                ParentStudent.objects.filter(parent=parent, is_verified=True)
                .select_related("student__user", "student__school_class", "student__section")
            )
            child_id = self.request.GET.get("child")
            if child_id:
                match = next((l for l in links if str(l.student_id) == str(child_id)), None)
                selected_student = match.student if match else (links[0].student if links else None)
            elif links:
                selected_student = links[0].student

        ctx["child_links"] = links
        ctx["selected_student"] = selected_student
        ctx["attendance_pct"] = 0
        ctx["attendance_records"] = []
        ctx["exam_results"] = []
        ctx["pending_assignments"] = []
        ctx["fee_pending"] = 0
        ctx["fee_paid"] = 0
        ctx["teachers"] = []

        if selected_student:
            from academics.models import ClassSubject
            from attendance.models import Attendance
            from assignment.models import Assignment, AssignmentSubmission
            from examination.models import Marks
            from fees.models import FeePayment, FeeStructure

            att = Attendance.objects.filter(student=selected_student).order_by("-date")
            total = att.count()
            present = att.filter(status__in=["PRESENT", "LATE"]).count()
            ctx["attendance_pct"] = round((present / total) * 100, 1) if total else 0
            ctx["attendance_records"] = att[:10]
            ctx["exam_results"] = Marks.objects.filter(student=selected_student).select_related(
                "exam_subject__subject", "exam_subject__examination"
            )[:8]

            if selected_student.school_class:
                done_ids = AssignmentSubmission.objects.filter(student=selected_student).values_list("assignment_id", flat=True)
                ctx["pending_assignments"] = Assignment.objects.filter(
                    school_class=selected_student.school_class
                ).exclude(id__in=done_ids)[:5]
                ctx["teachers"] = ClassSubject.objects.filter(
                    school_class=selected_student.school_class
                ).select_related("teacher__user", "subject")
                total_due = (
                    FeeStructure.objects.filter(school_class=selected_student.school_class)
                    .aggregate(total=Sum("amount"))["total"]
                    or 0
                )
            else:
                total_due = 0

            paid = (
                FeePayment.objects.filter(student=selected_student, status="PAID")
                .aggregate(total=Sum("amount_paid"))["total"]
                or 0
            )
            ctx["fee_paid"] = paid
            ctx["fee_pending"] = max(0, total_due - paid)

        return ctx


class ParentListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STAFF)
    model = Parent
    template_name = "parent/list.html"
    context_object_name = "parents"
    paginate_by = 20

    def get_queryset(self):
        qs = Parent.objects.select_related("user").prefetch_related("student_links__student__user")
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(parent_id__icontains=q)
                | Q(user__first_name__icontains=q)
                | Q(user__last_name__icontains=q)
                | Q(user__email__icontains=q)
            )
        return qs


class ParentCreateView(RoleRequiredMixin, FormView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    form_class = ParentCreateForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("parent:list")
    extra_context = {"page_title": "Register Parent", "cancel_url": reverse_lazy("parent:list")}

    def form_valid(self, form):
        parent = form.save()
        log_action("CREATE", "Parent", parent.id, new_value={"parent_id": parent.parent_id})
        messages.success(self.request, f"Parent registered with Unique ID {parent.parent_id}.")
        return super().form_valid(form)


class ParentLinkStudentView(RoleRequiredMixin, FormView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    form_class = ParentStudentLinkForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("parent:list")
    extra_context = {"page_title": "Link Parent to Student", "cancel_url": reverse_lazy("parent:list")}

    def form_valid(self, form):
        link = form.save(commit=False)
        if link.is_verified:
            link.verified_by = self.request.user
        link.save()
        log_action(
            "LINK_PARENT_STUDENT",
            "ParentStudent",
            link.id,
            new_value={
                "parent_id": link.parent.parent_id,
                "student_id": link.student.student_id,
                "relationship": link.relationship_type,
                "verified": link.is_verified,
            },
        )
        messages.success(self.request, f"Linked {link.parent.parent_id} to {link.student.student_id}.")
        return super().form_valid(form)


class ParentVerifyLinkView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL,)

    def post(self, request, pk):
        link = get_object_or_404(ParentStudent, pk=pk)
        link.is_verified = True
        link.verified_by = request.user
        link.save(update_fields=["is_verified", "verified_by", "updated_at"])
        log_action("VERIFY_PARENT_LINK", "ParentStudent", link.id, new_value={"verified": True})
        messages.success(request, "Parent-student relationship verified.")
        return redirect("parent:list")
