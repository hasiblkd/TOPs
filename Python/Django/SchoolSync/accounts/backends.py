from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q

User = get_user_model()


class SchoolSyncAuthBackend(ModelBackend):
    """Authenticate using email OR Student ID, Parent ID, Teacher ID, or Staff ID."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        identifier = (username or kwargs.get("email") or "").strip()
        if not identifier or not password:
            return None

        user = (
            User.objects.filter(
                Q(email__iexact=identifier)
                | Q(student_profile__student_id__iexact=identifier)
                | Q(parent_profile__parent_id__iexact=identifier)
                | Q(teacher_profile__teacher_id__iexact=identifier)
                | Q(staff_profile__staff_id__iexact=identifier)
            )
            .distinct()
            .first()
        )
        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
