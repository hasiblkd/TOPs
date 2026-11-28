"""Database models for tasks and categories."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


hex_color_validator = RegexValidator(
    regex=r'^#[0-9A-Fa-f]{6}$',
    message='Enter a valid hex color code (for example, #6366F1).',
)


class Category(models.Model):
    """User-owned task category."""

    DEFAULT_CATEGORIES = [
        ('Personal', '#6366F1'),
        ('Education', '#0EA5E9'),
        ('Work', '#8B5CF6'),
        ('Shopping', '#F59E0B'),
        ('Health', '#22C55E'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='categories',
    )
    name = models.CharField(max_length=80)
    color = models.CharField(
        max_length=7,
        default='#6366F1',
        validators=[hex_color_validator],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'name'],
                name='unique_category_per_user',
            )
        ]

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()
        if not self.name:
            raise ValidationError({'name': 'Category name cannot be blank.'})

    @classmethod
    def seed_defaults_for_user(cls, user):
        """Create starter categories for a newly registered user."""
        categories = [
            cls(user=user, name=name, color=color)
            for name, color in cls.DEFAULT_CATEGORIES
        ]
        cls.objects.bulk_create(categories, ignore_conflicts=True)

    def __str__(self):
        return self.name


class TaskQuerySet(models.QuerySet):
    """Reusable queryset filters for task status and schedule."""

    def for_user(self, user):
        return self.filter(user=user)

    def overdue(self):
        now = timezone.localtime()
        today = now.date()
        current_time = now.time()
        return self.exclude(status=Task.STATUS_COMPLETED).filter(
            Q(due_date__lt=today)
            | Q(due_date=today, due_time__isnull=False, due_time__lt=current_time)
        )

    def due_today(self):
        today = timezone.localdate()
        return self.filter(due_date=today)

    def upcoming(self):
        today = timezone.localdate()
        return self.exclude(status=Task.STATUS_COMPLETED).filter(
            due_date__gt=today
        )

    def completed(self):
        return self.filter(status=Task.STATUS_COMPLETED)

    def active(self):
        return self.exclude(status=Task.STATUS_COMPLETED)


class Task(models.Model):
    """User-owned to-do task with priority, schedule, status, and category."""

    PRIORITY_LOW = 'low'
    PRIORITY_MEDIUM = 'medium'
    PRIORITY_HIGH = 'high'
    PRIORITY_CHOICES = [
        (PRIORITY_LOW, 'Low'),
        (PRIORITY_MEDIUM, 'Medium'),
        (PRIORITY_HIGH, 'High'),
    ]

    STATUS_PENDING = 'pending'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_COMPLETED = 'completed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_COMPLETED, 'Completed'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tasks',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks',
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default=PRIORITY_MEDIUM,
    )
    due_date = models.DateField(null=True, blank=True)
    due_time = models.TimeField(null=True, blank=True)
    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = TaskQuerySet.as_manager()

    class Meta:
        ordering = ['due_date', '-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['user', 'due_date']),
            models.Index(fields=['user', 'priority']),
        ]

    def clean(self):
        super().clean()
        if self.title:
            self.title = self.title.strip()
        if not self.title:
            raise ValidationError({'title': 'Task title cannot be blank.'})

        if self.due_time and not self.due_date:
            raise ValidationError({
                'due_time': 'Please select a due date when specifying a due time.'
            })

        if self.category and self.user_id and self.category.user_id != self.user_id:
            raise ValidationError({
                'category': 'Selected category does not belong to this user.'
            })

    @property
    def is_overdue(self) -> bool:
        if self.status == self.STATUS_COMPLETED or not self.due_date:
            return False
        now = timezone.localtime()
        today = now.date()
        if self.due_date < today:
            return True
        if self.due_date == today and self.due_time and self.due_time < now.time():
            return True
        return False

    @property
    def is_due_today(self) -> bool:
        return bool(self.due_date and self.due_date == timezone.localdate())

    def __str__(self):
        return self.title
