from django.contrib import admin
from .models import Announcement, Notification, WhatsAppConsent

admin.site.register(Notification)
admin.site.register(WhatsAppConsent)
admin.site.register(Announcement)
