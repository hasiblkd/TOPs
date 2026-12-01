from django import forms
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView
from accounts.models import Role
from utils.rbac import RoleRequiredMixin
from .models import Bus, Driver, Route, StudentTransportAllocation


class BusForm(forms.ModelForm):
    class Meta:
        model = Bus
        fields = ("bus_number", "registration_number", "capacity", "driver", "gps_device_id")
        widgets = {
            "bus_number": forms.TextInput(attrs={"class": "form-control"}),
            "registration_number": forms.TextInput(attrs={"class": "form-control"}),
            "capacity": forms.NumberInput(attrs={"class": "form-control"}),
            "driver": forms.Select(attrs={"class": "form-select"}),
            "gps_device_id": forms.TextInput(attrs={"class": "form-control"}),
        }


class RouteForm(forms.ModelForm):
    class Meta:
        model = Route
        fields = ("name", "bus", "monthly_fee", "stops_summary")
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "bus": forms.Select(attrs={"class": "form-select"}),
            "monthly_fee": forms.NumberInput(attrs={"class": "form-control"}),
            "stops_summary": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }


class AllocationForm(forms.ModelForm):
    class Meta:
        model = StudentTransportAllocation
        fields = ("student", "route", "pickup_stop", "is_active")
        widgets = {
            "student": forms.Select(attrs={"class": "form-select"}),
            "route": forms.Select(attrs={"class": "form-select"}),
            "pickup_stop": forms.TextInput(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class TransportListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF, Role.Code.STUDENT, Role.Code.PARENT, Role.Code.TEACHER)
    model = Route
    template_name = "transport/list.html"
    context_object_name = "routes"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["buses"] = Bus.objects.select_related("driver")
        ctx["allocations"] = StudentTransportAllocation.objects.select_related("student__user", "route")
        return ctx


class BusCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    model = Bus
    form_class = BusForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("transport:list")
    extra_context = {"page_title": "Add Bus", "cancel_url": reverse_lazy("transport:list")}


class RouteCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    model = Route
    form_class = RouteForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("transport:list")
    extra_context = {"page_title": "Add Route", "cancel_url": reverse_lazy("transport:list")}


class AllocationCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    model = StudentTransportAllocation
    form_class = AllocationForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("transport:list")
    extra_context = {"page_title": "Allocate Student to Route", "cancel_url": reverse_lazy("transport:list")}
