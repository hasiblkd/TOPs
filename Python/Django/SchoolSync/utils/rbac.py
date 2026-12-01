from functools import wraps
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Backend-enforced role & module-permission verification for class-based views."""
    allowed_roles = ()
    required_permission = None

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated or not user.is_active:
            return False
        if user.is_superuser:
            return True
        if self.allowed_roles and not user.has_any_role(self.allowed_roles):
            return False
        if self.required_permission and not user.has_module_permission(self.required_permission):
            return False
        return True


def role_required(*roles, permission=None):
    """Decorator enforcing backend RBAC for function-based views."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                from django.contrib.auth.views import redirect_to_login
                return redirect_to_login(request.get_full_path())
            if not user.is_active:
                raise PermissionDenied("Account is deactivated.")
            if user.is_superuser:
                return view_func(request, *args, **kwargs)
            if roles and not user.has_any_role(roles):
                raise PermissionDenied("You do not have the required role.")
            if permission and not user.has_module_permission(permission):
                raise PermissionDenied("You do not have the required permission.")
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator
