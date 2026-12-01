from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import FormView, ListView, TemplateView
from accounts.models import Role
from audit_logs.services import log_action
from utils.rbac import RoleRequiredMixin
from .forms import StaffCreateForm, StaffDutyForm, StaffLeaveForm
from .models import Staff, StaffAttendance, StaffDuty, StaffLeave


class StaffDashboardView(RoleRequiredMixin, TemplateView):
    allowed_roles = (Role.Code.STAFF, Role.Code.PRINCIPAL)
    template_name = "staff/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        staff = getattr(self.request.user, "staff_profile", None)
        ctx["staff"] = staff
        if staff:
            ctx["duties"] = StaffDuty.objects.filter(staff=staff)[:10]
            ctx["leaves"] = StaffLeave.objects.filter(staff=staff)[:5]
            ctx["attendances"] = StaffAttendance.objects.filter(staff=staff)[:10]
        else:
            ctx["duties"] = StaffDuty.objects.select_related("staff__user")[:10]
        return ctx


class StaffListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    model = Staff
    template_name = "staff/list.html"
    context_object_name = "staff_list"
    paginate_by = 20

    def get_queryset(self):
        qs = Staff.objects.select_related("user")
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(staff_id__icontains=q)
                | Q(user__first_name__icontains=q)
                | Q(department__icontains=q)
            )
        return qs


class StaffCreateView(RoleRequiredMixin, FormView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    form_class = StaffCreateForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("staff:list")
    extra_context = {"page_title": "Register Staff Member", "cancel_url": reverse_lazy("staff:list")}

    def form_valid(self, form):
        staff = form.save()
        log_action("CREATE", "Staff", staff.id, new_value={"staff_id": staff.staff_id})
        messages.success(self.request, f"Staff registered with ID {staff.staff_id}.")
        return super().form_valid(form)


class StaffLeaveView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.STAFF, Role.Code.PRINCIPAL)

    def get(self, request):
        staff = getattr(request.user, "staff_profile", None)
        leaves = StaffLeave.objects.select_related("staff__user") if request.user.has_role(Role.Code.PRINCIPAL) else (
            StaffLeave.objects.filter(staff=staff) if staff else StaffLeave.objects.none()
        )
        return render(request, "staff/leaves.html", {"leaves": leaves, "form": StaffLeaveForm(), "staff": staff})

    def post(self, request):
        staff = getattr(request.user, "staff_profile", None)
        if not staff:
            messages.error(request, "Staff profile required.")
            return redirect("staff:leaves")
        form = StaffLeaveForm(request.POST)
        if form.is_valid():
            leave = form.save(commit=False)
            leave.staff = staff
            leave.save()
            messages.success(request, "Leave submitted.")
        return redirect("staff:leaves")


class StaffDutyView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.STAFF, Role.Code.PRINCIPAL)

    def get(self, request):
        staff = getattr(request.user, "staff_profile", None)
        duties = StaffDuty.objects.select_related("staff__user") if request.user.has_role(Role.Code.PRINCIPAL) else (
            StaffDuty.objects.filter(staff=staff) if staff else StaffDuty.objects.none()
        )
        return render(request, "staff/duties.html", {"duties": duties, "form": StaffDutyForm()})

    def post(self, request):
        if "toggle_duty" in request.POST:
            duty = get_object_or_404(StaffDuty, pk=request.POST.get("toggle_duty"))
            duty.is_completed = not duty.is_completed
            duty.save(update_fields=["is_completed", "updated_at"])
            return redirect("staff:duties")
        if request.user.has_role(Role.Code.PRINCIPAL):
            form = StaffDutyForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Duty assigned.")
        return redirect("staff:duties")
