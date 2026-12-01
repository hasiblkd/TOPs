import requests
from django.conf import settings
from .models import Notification, WhatsAppConsent


def dispatch_whatsapp_notification(user, title: str, message: str, dedup_key: str = "") -> Notification:
    """Send WhatsApp alert via Meta Cloud API with consent check and dedup."""
    if dedup_key and Notification.objects.filter(
        user=user, channel=Notification.Channel.WHATSAPP, dedup_key=dedup_key, status=Notification.Status.SENT
    ).exists():
        return Notification.objects.filter(user=user, channel=Notification.Channel.WHATSAPP, dedup_key=dedup_key).first()

    notif = Notification.objects.create(
        user=user,
        channel=Notification.Channel.WHATSAPP,
        title=title,
        message=message,
        dedup_key=dedup_key,
        status=Notification.Status.PENDING,
    )

    consent = getattr(user, "whatsapp_consent", None)
    if consent and not consent.opted_in:
        notif.status = Notification.Status.FAILED
        notif.error_message = "User opted out of WhatsApp notifications."
        notif.save(update_fields=["status", "error_message", "updated_at"])
        return notif

    phone = (consent.phone_number if consent else user.phone) or ""
    if not phone:
        notif.status = Notification.Status.FAILED
        notif.error_message = "No phone number configured."
        notif.save(update_fields=["status", "error_message", "updated_at"])
        return notif

    token = getattr(settings, "WHATSAPP_TOKEN", "")
    phone_id = getattr(settings, "WHATSAPP_PHONE_ID", "")
    if not token or token == "your_meta_token" or not phone_id or phone_id == "your_phone_id":
        # Safe sandbox/dev mode: record simulated send without hitting Meta endpoint with dummy credentials
        notif.status = Notification.Status.SENT
        notif.error_message = "Simulated delivery (configure WHATSAPP_TOKEN & WHATSAPP_PHONE_ID for live Cloud API)."
        notif.save(update_fields=["status", "error_message", "updated_at"])
        return notif

    url = f"https://graph.facebook.com/{settings.WHATSAPP_API_VERSION}/{phone_id}/messages"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "messaging_product": "whatsapp",
        "to": phone,
        "type": "text",
        "text": {"body": f"{title}\n{message}"},
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        if resp.status_code in (200, 201):
            notif.status = Notification.Status.SENT
        else:
            notif.status = Notification.Status.FAILED
            notif.retry_count += 1
            notif.error_message = resp.text[:500]
    except Exception as exc:
        notif.status = Notification.Status.FAILED
        notif.retry_count += 1
        notif.error_message = str(exc)[:500]
    notif.save(update_fields=["status", "retry_count", "error_message", "updated_at"])
    return notif
