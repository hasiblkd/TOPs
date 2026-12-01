from decimal import Decimal
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, ListView
from accounts.models import Role
from utils.rbac import RoleRequiredMixin
from .forms import AssignmentForm, SubmissionForm
from .models import Assignment, AssignmentSubmission


class AssignmentListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STUDENT, Role.Code.PARENT)
    model = Assignment
    template_name = "assignment/list.html"
    context_object_name = "assignments"
    paginate_by = 20

    def get_queryset(self):
        qs = Assignment.objects.select_related("school_class", "subject", "created_by")
        user = self.request.user
        if user.has_role(Role.Code.STUDENT) and hasattr(user, "student_profile") and user.student_profile.school_class:
            return qs.filter(school_class=user.student_profile.school_class)
        if user.has_role(Role.Code.PARENT) and hasattr(user, "parent_profile"):
            class_ids = user.parent_profile.student_links.filter(is_verified=True).values_list("student__school_class_id", flat=True)
            return qs.filter(school_class_id__in=class_ids)
        return qs


class AssignmentCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER)
    model = Assignment
    form_class = AssignmentForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("assignment:list")
    extra_context = {"page_title": "Create Assignment", "cancel_url": reverse_lazy("assignment:list")}

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, "Assignment published.")
        return super().form_valid(form)


class AssignmentDetailSubmitView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STUDENT, Role.Code.PARENT)
    template_name = "assignment/detail.html"

    def get(self, request, pk):
        assignment = get_object_or_404(Assignment.objects.select_related("school_class", "subject"), pk=pk)
        student = getattr(request.user, "student_profile", None)
        my_submission = AssignmentSubmission.objects.filter(assignment=assignment, student=student).first() if student else None
        submissions = assignment.submissions.select_related("student__user") if request.user.has_any_role((Role.Code.PRINCIPAL, Role.Code.TEACHER)) else []
        return render(
            request,
            self.template_name,
            {
                "assignment": assignment,
                "form": SubmissionForm(),
                "my_submission": my_submission,
                "submissions": submissions,
            },
        )

    def post(self, request, pk):
        assignment = get_object_or_404(Assignment, pk=pk)
        if request.user.has_any_role((Role.Code.PRINCIPAL, Role.Code.TEACHER)) and "grade_sub_id" in request.POST:
            sub = get_object_or_404(AssignmentSubmission, pk=request.POST["grade_sub_id"], assignment=assignment)
            marks_val = request.POST.get("marks_awarded")
            sub.marks_awarded = Decimal(marks_val) if marks_val else None
            sub.feedback = request.POST.get("feedback", "")
            sub.save(update_fields=["marks_awarded", "feedback", "updated_at"])
            messages.success(request, "Submission graded.")
            return redirect("assignment:detail", pk=pk)

        student = getattr(request.user, "student_profile", None)
        if not student:
            messages.error(request, "Only students can submit assignments.")
            return redirect("assignment:detail", pk=pk)
        form = SubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            sub, _ = AssignmentSubmission.objects.update_or_create(
                assignment=assignment,
                student=student,
                defaults={
                    "file": form.cleaned_data["file"],
                    "notes": form.cleaned_data["notes"],
                    "is_late": timezone.now() > assignment.due_date,
                },
            )
            messages.success(request, "Assignment submitted successfully.")
        else:
            messages.error(request, "Invalid file submission.")
        return redirect("assignment:detail", pk=pk)
