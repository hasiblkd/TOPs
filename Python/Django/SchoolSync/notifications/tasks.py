from celery import shared_task
from attendance.models import Attendance
from parent.models import ParentStudent
from .models import Notification
from .services import dispatch_whatsapp_notification


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_absent_whatsapp_notifications(self, attendance_id: int):
    attendance = Attendance.objects.select_related("student__user", "school_class").filter(pk=attendance_id).first()
    if not attendance or attendance.status != Attendance.Status.ABSENT:
        return "Skipped"

    student = attendance.student
    date_str = attendance.date.strftime("%Y-%m-%d")
    title = "Attendance Alert: Student Marked Absent"
    msg = (
        f"{student.user.get_full_name() or student.student_id} ({student.student_id}) "
        f"was marked ABSENT on {date_str}."
    )
    dedup = f"absent:{student.id}:{date_str}"

    # In-app + WhatsApp for student
    Notification.objects.get_or_create(
        user=student.user,
        channel=Notification.Channel.IN_APP,
        dedup_key=dedup,
        defaults={"title": title, "message": msg, "status": Notification.Status.SENT},
    )
    dispatch_whatsapp_notification(student.user, title, msg, dedup_key=dedup)

    # In-app + WhatsApp for verified parents
    for link in ParentStudent.objects.filter(student=student, is_verified=True).select_related("parent__user"):
        parent_user = link.parent.user
        Notification.objects.get_or_create(
            user=parent_user,
            channel=Notification.Channel.IN_APP,
            dedup_key=f"{dedup}:p:{parent_user.id}",
            defaults={"title": title, "message": msg, "status": Notification.Status.SENT},
        )
        dispatch_whatsapp_notification(parent_user, title, msg, dedup_key=f"{dedup}:p:{parent_user.id}")

    return f"Notified for {student.student_id} on {date_str}"
