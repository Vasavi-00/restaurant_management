from django.contrib import admin

from .models import Restaurant


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "city",
        "area",
        "approval_status",
        "commission_percentage",
        "is_open",
        "is_active",
        "rating",
    )
    list_filter = (
        "approval_status",
        "is_open",
        "is_active",
        "is_delivery_available",
        "is_featured",
        "city",
    )
    search_fields = ("name", "area", "city", "cuisine_types")
    prepopulated_fields = {"slug": ("name",)}
