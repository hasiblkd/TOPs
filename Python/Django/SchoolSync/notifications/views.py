from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView
from accounts.models import Role
from utils.rbac import RoleRequiredMixin
from .models import Announcement, Notification, WhatsAppConsent


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ("title", "body", "target_role")
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "body": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "target_role": forms.Select(attrs={"class": "form-select"}),
        }


class NotificationListView(LoginRequiredMixin, ListView):
    model = Notification
    template_name = "notifications/list.html"
    context_object_name = "notifications"
    paginate_by = 25

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["announcements"] = Announcement.objects.all()[:10]
        ctx["consent"] = WhatsAppConsent.objects.filter(user=self.request.user).first()
        return ctx


class NotificationMarkReadView(LoginRequiredMixin, View):
    def post(self, request, pk=None):
        if pk:
            n = get_object_or_404(Notification, pk=pk, user=request.user)
            n.is_read = True
            n.save(update_fields=["is_read"])
        else:
            Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return redirect("notifications:list")


class WhatsAppConsentToggleView(LoginRequiredMixin, View):
    def post(self, request):
        phone = request.POST.get("phone_number", request.user.phone or "").strip()
        opted_in = request.POST.get("opted_in") == "on"
        consent, _ = WhatsAppConsent.objects.update_or_create(
            user=request.user,
            defaults={"phone_number": phone, "opted_in": opted_in},
        )
        messages.success(request, f"WhatsApp notifications {'enabled' if consent.opted_in else 'paused'}.")
        return redirect("notifications:list")


class AnnouncementCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER)
    model = Announcement
    form_class = AnnouncementForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("notifications:list")
    extra_context = {"page_title": "Publish Announcement", "cancel_url": reverse_lazy("notifications:list")}

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, "Announcement published.")
        return super().form_valid(form)
