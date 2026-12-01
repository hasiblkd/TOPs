from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView
from accounts.models import Role
from academics.models import SchoolClass
from utils.rbac import RoleRequiredMixin
from .forms import TimetableEntryForm
from .models import TimetableEntry


class TimetableListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STUDENT, Role.Code.PARENT, Role.Code.STAFF)
    model = TimetableEntry
    template_name = "timetable/list.html"
    context_object_name = "entries"

    def get_queryset(self):
        qs = TimetableEntry.objects.select_related("school_class", "section", "subject", "teacher__user")
        user = self.request.user
        class_id = self.request.GET.get("class_id", "").strip()
        if user.has_role(Role.Code.STUDENT) and hasattr(user, "student_profile") and user.student_profile.school_class:
            qs = qs.filter(school_class=user.student_profile.school_class)
        elif user.has_role(Role.Code.TEACHER) and not user.has_role(Role.Code.PRINCIPAL) and hasattr(user, "teacher_profile"):
            qs = qs.filter(teacher=user.teacher_profile)
        elif class_id:
            qs = qs.filter(school_class_id=class_id)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["classes"] = SchoolClass.objects.all()
        return ctx


class TimetableCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    model = TimetableEntry
    form_class = TimetableEntryForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("timetable:list")
    extra_context = {"page_title": "Add Timetable Slot (Conflict Checked)", "cancel_url": reverse_lazy("timetable:list")}

    def form_valid(self, form):
        messages.success(self.request, "Timetable slot added without conflicts.")
        return super().form_valid(form)
