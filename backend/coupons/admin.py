from django.contrib import admin

from .models import Coupon


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "title",
        "restaurant",
        "discount_type",
        "discount_value",
        "min_order_amount",
        "used_count",
        "is_active",
    )
    list_filter = ("discount_type", "is_active", "restaurant")
    search_fields = ("code", "title", "description")
