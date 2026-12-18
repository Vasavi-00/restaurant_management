from django.contrib import admin

from .models import Address


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ("user", "label", "area", "city", "postal_code", "is_default")
    list_filter = ("label", "is_default", "city")
    search_fields = ("user__username", "full_name", "area", "city", "postal_code")
