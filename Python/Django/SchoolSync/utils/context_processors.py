from django.utils import timezone


def schoolsync_globals(request):
    """Provide global unread notification counts, user roles, and school settings to templates."""
    unread_count = 0
    recent_notifications = []
    primary_role = None
    school_name = "SchoolSync"
    if request.user.is_authenticated:
        primary_role = request.user.primary_role
        try:
            from notifications.models import Notification
            qs = Notification.objects.filter(user=request.user, is_read=False).order_by("-created_at")
            unread_count = qs.count()
            recent_notifications = list(qs[:5])
        except Exception:
            pass
    try:
        from principal.models import SchoolSetting
        setting = SchoolSetting.objects.first()
        if setting:
            school_name = setting.school_name
    except Exception:
        pass
    return {
        "school_name": school_name,
        "unread_notification_count": unread_count,
        "recent_notifications": recent_notifications,
        "primary_role": primary_role,
        "current_year": timezone.now().year,
    }
