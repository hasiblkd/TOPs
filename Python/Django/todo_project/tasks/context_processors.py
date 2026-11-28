"""Context processors providing sidebar task counts for authenticated users."""

from django.db.models import Count, Q
from django.utils import timezone

from .models import Task


def sidebar_counts(request):
    """Return lightweight sidebar badge counts for the logged-in user."""
    if not request.user.is_authenticated:
        return {}

    now = timezone.localtime()
    today = now.date()
    current_time = now.time()

    counts = Task.objects.for_user(request.user).aggregate(
        all_count=Count('id'),
        today_count=Count('id', filter=Q(due_date=today)),
        upcoming_count=Count(
            'id',
            filter=Q(due_date__gt=today) & ~Q(status=Task.STATUS_COMPLETED),
        ),
        completed_count=Count('id', filter=Q(status=Task.STATUS_COMPLETED)),
        overdue_count=Count(
            'id',
            filter=(
                ~Q(status=Task.STATUS_COMPLETED)
                & (
                    Q(due_date__lt=today)
                    | Q(
                        due_date=today,
                        due_time__isnull=False,
                        due_time__lt=current_time,
                    )
                )
            ),
        ),
    )
    return {'sidebar_counts': counts}
