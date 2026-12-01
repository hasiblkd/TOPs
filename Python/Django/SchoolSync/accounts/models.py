from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from utils.models import TimeStampedModel


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        return self._create_user(email, password, **extra_fields)


class Role(TimeStampedModel):
    class Code(models.TextChoices):
        PRINCIPAL = "PRINCIPAL", "Principal / Admin"
        TEACHER = "TEACHER", "Teacher"
        STUDENT = "STUDENT", "Student"
        PARENT = "PARENT", "Parent"
        STAFF = "STAFF", "Staff"

    code = models.CharField(max_length=20, choices=Code.choices, unique=True)
    name = models.CharField(max_length=60)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name


class ModulePermission(TimeStampedModel):
    codename = models.CharField(max_length=100, unique=True, db_index=True)
    name = models.CharField(max_length=120)
    module = models.CharField(max_length=50, db_index=True)
    roles = models.ManyToManyField(Role, related_name="permissions", blank=True)

    class Meta:
        ordering = ("module", "codename")

    def __str__(self):
        return f"{self.module}: {self.codename}"


class User(AbstractUser):
    username = None
    email = models.EmailField("email address", unique=True, db_index=True)
    phone = models.CharField(max_length=20, blank=True, db_index=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    roles = models.ManyToManyField(Role, related_name="users", blank=True)
    ai_daily_limit = models.PositiveIntegerField(
        default=20,
        help_text="Maximum AI queries per day (0 = unlimited).",
    )
    preferred_theme = models.CharField(
        max_length=10,
        choices=[("light", "Light"), ("dark", "Dark")],
        default="light",
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()

    class Meta:
        ordering = ("first_name", "last_name", "email")

    def __str__(self):
        full = self.get_full_name().strip()
        return f"{full} ({self.email})" if full else self.email

    @property
    def primary_role(self) -> str | None:
        if self.is_superuser:
            return Role.Code.PRINCIPAL
        priority = [
            Role.Code.PRINCIPAL,
            Role.Code.TEACHER,
            Role.Code.STAFF,
            Role.Code.PARENT,
            Role.Code.STUDENT,
        ]
        codes = set(self.roles.values_list("code", flat=True))
        for code in priority:
            if code in codes:
                return code
        return next(iter(codes), None)

    def has_role(self, role_code: str) -> bool:
        if self.is_superuser and role_code == Role.Code.PRINCIPAL:
            return True
        return self.roles.filter(code=role_code).exists()

    def has_any_role(self, role_codes) -> bool:
        if self.is_superuser:
            return True
        return self.roles.filter(code__in=list(role_codes)).exists()

    def has_module_permission(self, codename: str) -> bool:
        if self.is_superuser or self.has_role(Role.Code.PRINCIPAL):
            return True
        return self.roles.filter(permissions__codename=codename).exists()

    def add_role(self, role_code: str):
        role, _ = Role.objects.get_or_create(
            code=role_code,
            defaults={"name": Role.Code(role_code).label},
        )
        self.roles.add(role)
        return role


class LoginHistory(models.Model):
    """Record each login attempt or successful login for a user."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="login_histories",
    )
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    identifier_used = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ("-timestamp",)
        verbose_name = "Login History"
        verbose_name_plural = "Login Histories"

    def __str__(self):
        return f"{self.user.email} @ {self.timestamp:%Y-%m-%d %H:%M}"
