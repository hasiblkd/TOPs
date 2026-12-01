from django.views.generic import ListView
from accounts.models import Role
from utils.rbac import RoleRequiredMixin
from .models import AuditLog


class AuditLogListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    model = AuditLog
    template_name = "audit_logs/list.html"
    context_object_name = "logs"
    paginate_by = 30

    def get_queryset(self):
        qs = AuditLog.objects.select_related("user")
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(model_name__icontains=q) | qs.filter(action__icontains=q)
        return qs
