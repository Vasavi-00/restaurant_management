from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import DeliveryPartnerProfile, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "email", "role", "phone", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_active")

    fieldsets = UserAdmin.fieldsets + (
        ("Additional Information", {
            "fields": ("role", "phone"),
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Additional Information", {
            "fields": ("role", "phone"),
        }),
    )


@admin.register(DeliveryPartnerProfile)
class DeliveryPartnerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "vehicle_type", "vehicle_number", "is_online", "is_verified")
    list_filter = ("vehicle_type", "is_online", "is_verified")
    search_fields = ("user__username", "vehicle_number", "license_number")