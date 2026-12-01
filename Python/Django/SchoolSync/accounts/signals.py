from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from .models import LoginHistory


@receiver(user_logged_in)
def record_login(sender, request, user, **kwargs):
    ip = None
    ua = ""
    identifier = ""
    if request:
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        ip = xff.split(",")[0].strip() if xff else request.META.get("REMOTE_ADDR")
        ua = request.META.get("HTTP_USER_AGENT", "")
        identifier = request.POST.get("username", user.email)
    LoginHistory.objects.create(
        user=user,
        ip_address=ip,
        user_agent=ua,
        identifier_used=identifier[:120],
    )
