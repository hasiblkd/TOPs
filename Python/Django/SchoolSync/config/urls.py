from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("accounts.urls")),
    path("principal/", include("principal.urls")),
    path("student/", include("student.urls")),
    path("teacher/", include("teacher.urls")),
    path("parent/", include("parent.urls")),
    path("staff/", include("staff.urls")),
    path("academics/", include("academics.urls")),
    path("attendance/", include("attendance.urls")),
    path("examination/", include("examination.urls")),
    path("assignments/", include("assignment.urls")),
    path("timetable/", include("timetable.urls")),
    path("fees/", include("fees.urls")),
    path("chat/", include("communication.urls")),
    path("notifications/", include("notifications.urls")),
    path("transport/", include("transport.urls")),
    path("library/", include("library.urls")),
    path("events/", include("events.urls")),
    path("discipline/", include("discipline.urls")),
    path("certificates/", include("certificates.urls")),
    path("inventory/", include("inventory.urls")),
    path("admissions/", include("admissions.urls")),
    path("analytics/", include("analytics.urls")),
    path("audit-logs/", include("audit_logs.urls")),
    path("backups/", include("backups.urls")),
    path("digital-id/", include("digital_id.urls")),
    path("complaints/", include("complaints.urls")),
    path("ai-assistant/", include("ai_assistant.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
