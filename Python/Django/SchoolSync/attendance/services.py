from django.db import transaction
from django.db.models import Count, Q
from audit_logs.services import log_action
from notifications.tasks import send_absent_whatsapp_notifications
from .models import Attendance


def mark_student_attendance(*, student, date, status, marked_by, subject=None, remarks=""):
    """Create or update attendance, log audit trail, and trigger WhatsApp alert on ABSENT."""
    with transaction.atomic():
        existing = Attendance.objects.filter(student=student, date=date, subject=subject).first()
        old_status = existing.status if existing else None
        obj, created = Attendance.objects.update_or_create(
            student=student,
            date=date,
            subject=subject,
            defaults={
                "school_class": student.school_class,
                "section": student.section,
                "status": status,
                "marked_by": marked_by,
                "remarks": remarks,
            },
        )
        if created or old_status != status:
            log_action(
                "MARK_ATTENDANCE",
                "Attendance",
                obj.id,
                old_value=old_status,
                new_value={"student": student.student_id, "date": str(date), "status": status},
                user=marked_by,
            )

    if status == Attendance.Status.ABSENT:
        send_absent_whatsapp_notifications.delay(obj.id)
    return obj


def frequent_absentees(min_absences: int = 3):
    from student.models import Student
    return (
        Student.objects.annotate(
            absent_count=Count("attendances", filter=Q(attendances__status=Attendance.Status.ABSENT))
        )
        .filter(absent_count__gte=min_absences)
        .select_related("user", "school_class")
        .order_by("-absent_count")
    )
