from django.urls import path
from . import views

app_name = "notifications"

urlpatterns = [
    path("", views.NotificationListView.as_view(), name="list"),
    path("mark-read/", views.NotificationMarkReadView.as_view(), name="mark_all_read"),
    path("mark-read/<int:pk>/", views.NotificationMarkReadView.as_view(), name="mark_read"),
    path("whatsapp-consent/", views.WhatsAppConsentToggleView.as_view(), name="whatsapp_consent"),
    path("announcements/add/", views.AnnouncementCreateView.as_view(), name="announcement_add"),
]
