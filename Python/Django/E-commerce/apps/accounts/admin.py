from django.contrib import admin

from .models import ShippingAddress


@admin.register(ShippingAddress)
class ShippingAddressAdmin(admin.ModelAdmin):
    list_display = ("full_name", "user", "city", "state", "postal_code", "is_default")
    list_filter = ("is_default", "country", "state")
    search_fields = ("user__username", "user__email", "full_name", "city", "postal_code")
