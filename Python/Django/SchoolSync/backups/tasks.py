from datetime import timedelta
from io import StringIO
from pathlib import Path
from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.core.management import call_command
from django.template.loader import render_to_string
from django.utils import timezone
from accounts.models import User
from ai_assistant.models import AIQueryLog
from .models import BackupRecord


def create_database_backup(trigger_type=BackupRecord.TriggerType.MANUAL, user=None) -> BackupRecord:
    ts = timezone.now().strftime("%Y%m%d_%H%M%S")
    dest = Path(settings.BACKUP_DIR) / f"schoolsync_backup_{ts}.json"
    buf = StringIO()
    call_command("dumpdata", exclude=["contenttypes", "auth.permission", "sessions.session"], stdout=buf)
    data = buf.getvalue()
    dest.write_text(data, encoding="utf-8")
    return BackupRecord.objects.create(
        file_path=str(dest),
        size_bytes=dest.stat().st_size,
        trigger_type=trigger_type,
        status="COMPLETED",
        created_by=user,
    )


@shared_task
def run_scheduled_backup():
    record = create_database_backup(trigger_type=BackupRecord.TriggerType.SCHEDULED)
    return f"Backup created: {record.file_path}"


@shared_task
def send_daily_ai_tip_email():
    """Send each active user with AI queries today/yesterday an HTML summary email."""
    since = timezone.now() - timedelta(days=1)
    users = User.objects.filter(is_active=True, ai_queries__created_at__gte=since).distinct()
    sent = 0
    for user in users:
        if not user.email:
            continue
        tips = list(AIQueryLog.objects.filter(user=user, created_at__gte=since).order_by("-created_at"))
        if not tips:
            continue
        html = render_to_string("email/daily_tips.html", {"user": user, "tips": tips, "date": timezone.now().date()})
        text = "\n\n".join(f"Q: {t.prompt}\nTags: {t.tags or '-'}\nA: {t.response}" for t in tips)
        msg = EmailMultiAlternatives(
            subject="Your Daily SchoolSync AI Study Tips Summary",
            body=text,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email],
        )
        msg.attach_alternative(html, "text/html")
        msg.send(fail_silently=True)
        sent += 1
    return f"Sent {sent} daily AI summary emails."
