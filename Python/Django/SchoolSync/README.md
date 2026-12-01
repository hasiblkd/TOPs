# SchoolSync – Complete School Management & ERP System

SchoolSync is a modular Django 5 full-stack School Management & ERP application built with Django Templates, Bootstrap 5, Chart.js, Django Channels, Celery, Redis, and MySQL 8.4 LTS.

## Quick Start

1. Activate the virtual environment:
   ```bash
   source .venv/bin/activate
   ```
2. Run database migrations & seed sample accounts:
   ```bash
   python manage.py migrate
   python manage.py seed_demo
   ```
3. Start the ASGI server (supports HTTP + WebSockets):
   ```bash
   python manage.py runserver
   ```
4. Optional background workers (Redis required):
   ```bash
   celery -A config worker -l info
   celery -A config beat -l info
   ```

## Switching to MySQL 8.4 LTS

In `.env`, set `USE_SQLITE=False` and `USE_INMEMORY_CHANNELS=False` (or `CELERY_TASK_ALWAYS_EAGER=False`), then configure `DATABASE_*`, `REDIS_URL`, `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `AI_API_KEY`, and SMTP `EMAIL_*` settings.

## Seeded Demo Accounts (`seed_demo`)

| Role | Email | Alternative ID | Password |
|---|---|---|---|
| Principal | `principal@schoolsync.local` | — | `Admin@12345` |
| Teacher | `teacher@schoolsync.local` | `TCH-2026-0001` | `Teacher@123` |
| Student | `student@schoolsync.local` | `STU-2026-0001` | `Student@123` |
| Parent | `parent@schoolsync.local` | `PAR-2026-0001` | `Parent@123` |
| Staff | `staff@schoolsync.local` | `STF-2026-0001` | `Staff@123` |
