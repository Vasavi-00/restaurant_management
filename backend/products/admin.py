from django.contrib import admin

from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "restaurant",
        "category",
        "price",
        "discounted_price",
        "dietary_type",
        "is_available",
        "is_bestseller",
    )
    list_filter = ("dietary_type", "is_available", "is_bestseller", "is_featured", "category")
    search_fields = ("name", "restaurant__name", "description")
