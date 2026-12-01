import json
from .middleware import get_current_request
from .models import AuditLog


def log_action(action: str, model_name: str, object_id="", old_value=None, new_value=None, user=None):
    req = get_current_request()
    actor = user or (req.user if req and req.user.is_authenticated else None)
    ip = None
    if req:
        xff = req.META.get("HTTP_X_FORWARDED_FOR")
        ip = xff.split(",")[0].strip() if xff else req.META.get("REMOTE_ADDR")

    def _serialize(val):
        if val is None:
            return ""
        if isinstance(val, str):
            return val
        return json.dumps(val, default=str)

    return AuditLog.objects.create(
        user=actor,
        action=action,
        model_name=model_name,
        object_id=str(object_id),
        old_value=_serialize(old_value),
        new_value=_serialize(new_value),
        ip_address=ip,
    )
