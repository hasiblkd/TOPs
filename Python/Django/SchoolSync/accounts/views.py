from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import (
    PasswordChangeDoneView,
    PasswordChangeView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.core.cache import cache
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import ListView, UpdateView
from utils.export import csv_response
from .forms import ProfileUpdateForm, SchoolSyncLoginForm, StyledPasswordChangeForm
from .models import LoginHistory, Role, User


def _client_ip(request) -> str:
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    return xff.split(",")[0].strip() if xff else request.META.get("REMOTE_ADDR", "unknown")


def get_dashboard_url_for_user(user: User) -> str:
    role = user.primary_role
    mapping = {
        Role.Code.PRINCIPAL: "principal:dashboard",
        Role.Code.TEACHER: "teacher:dashboard",
        Role.Code.STUDENT: "student:dashboard",
        Role.Code.PARENT: "parent:dashboard",
        Role.Code.STAFF: "staff:dashboard",
    }
    return mapping.get(role, "accounts:profile")


class RoleRedirectView(LoginRequiredMixin, View):
    def get(self, request):
        return redirect(get_dashboard_url_for_user(request.user))


class SchoolSyncLoginView(View):
    template_name = "accounts/login.html"

    def get(self, request):
        if request.user.is_authenticated:
            return redirect(get_dashboard_url_for_user(request.user))
        return render(request, self.template_name, {"form": SchoolSyncLoginForm()})

    def post(self, request):
        ip = _client_ip(request)
        identifier = (request.POST.get("username") or "").strip().lower()
        rate_key = f"login_fail:{ip}:{identifier}"
        attempts = cache.get(rate_key, 0)
        limit = getattr(settings, "LOGIN_RATE_LIMIT_ATTEMPTS", 5)
        window = getattr(settings, "LOGIN_RATE_LIMIT_WINDOW_SECONDS", 300)

        if attempts >= limit:
            messages.error(
                request,
                f"Too many failed login attempts. Please wait {window // 60} minutes before trying again.",
            )
            return render(
                request,
                self.template_name,
                {"form": SchoolSyncLoginForm(request, data=request.POST)},
                status=429,
            )

        form = SchoolSyncLoginForm(request, data=request.POST)
        if form.is_valid():
            cache.delete(rate_key)
            user = form.get_user()
            login(request, user)
            next_url = request.POST.get("next") or request.GET.get("next")
            if next_url:
                return redirect(next_url)
            return redirect(get_dashboard_url_for_user(user))

        cache.set(rate_key, attempts + 1, timeout=window)
        return render(request, self.template_name, {"form": form}, status=401)


class SchoolSyncLogoutView(View):
    def post(self, request):
        logout(request)
        messages.info(request, "You have been signed out.")
        return redirect("accounts:login")

    def get(self, request):
        logout(request)
        messages.info(request, "You have been signed out.")
        return redirect("accounts:login")


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = ProfileUpdateForm
    template_name = "accounts/profile.html"
    success_url = reverse_lazy("accounts:profile")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, "Profile updated successfully.")
        return super().form_valid(form)


class LoginHistoryListView(LoginRequiredMixin, ListView):
    model = LoginHistory
    template_name = "accounts/login_history.html"
    context_object_name = "histories"
    paginate_by = 25

    def get_queryset(self):
        return LoginHistory.objects.filter(user=self.request.user)


class LoginHistoryCSVView(LoginRequiredMixin, View):
    def get(self, request):
        qs = LoginHistory.objects.filter(user=request.user).order_by("-timestamp")
        rows = [
            [
                item.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                item.identifier_used or request.user.email,
                item.ip_address or "",
                (item.user_agent or "")[:120],
            ]
            for item in qs
        ]
        return csv_response(
            "login_history.csv",
            ["Timestamp", "Identifier Used", "IP Address", "User Agent"],
            rows,
        )


class SchoolSyncPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    form_class = StyledPasswordChangeForm
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:password_change_done")


class SchoolSyncPasswordChangeDoneView(LoginRequiredMixin, PasswordChangeDoneView):
    template_name = "accounts/password_change_done.html"


class SchoolSyncPasswordResetView(PasswordResetView):
    template_name = "accounts/password_reset_form.html"
    email_template_name = "accounts/password_reset_email.html"
    success_url = reverse_lazy("accounts:password_reset_done")


class SchoolSyncPasswordResetDoneView(PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"


class SchoolSyncPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")


class SchoolSyncPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "accounts/password_reset_complete.html"
