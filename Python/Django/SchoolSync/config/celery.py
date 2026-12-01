import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("schoolsync")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

app.conf.beat_schedule = {
    "nightly-database-backup": {
        "task": "backups.tasks.run_scheduled_backup",
        "schedule": crontab(hour=2, minute=0),
    },
    "evening-ai-tip-summary": {
        "task": "backups.tasks.send_daily_ai_tip_email",
        "schedule": crontab(hour=20, minute=0),
    },
}
