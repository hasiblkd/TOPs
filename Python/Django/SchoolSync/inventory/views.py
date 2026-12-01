from django import forms
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView
from accounts.models import Role
from utils.rbac import RoleRequiredMixin
from .models import InventoryItem


class InventoryForm(forms.ModelForm):
    class Meta:
        model = InventoryItem
        fields = ("name", "category", "quantity", "unit_cost", "location", "condition", "last_purchased")
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "category": forms.TextInput(attrs={"class": "form-control"}),
            "quantity": forms.NumberInput(attrs={"class": "form-control"}),
            "unit_cost": forms.NumberInput(attrs={"class": "form-control"}),
            "location": forms.TextInput(attrs={"class": "form-control"}),
            "condition": forms.Select(attrs={"class": "form-select"}),
            "last_purchased": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        }


class InventoryListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    model = InventoryItem
    template_name = "inventory/list.html"
    context_object_name = "items"


class InventoryCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    model = InventoryItem
    form_class = InventoryForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("inventory:list")
    extra_context = {"page_title": "Add Inventory Asset", "cancel_url": reverse_lazy("inventory:list")}
