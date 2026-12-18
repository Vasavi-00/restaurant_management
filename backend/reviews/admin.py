from django.contrib import admin

from .models import FavoriteProduct, FavoriteRestaurant, Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("restaurant", "customer", "order", "rating", "created_at")
    list_filter = ("rating", "restaurant")
    search_fields = ("restaurant__name", "customer__username", "comment")


@admin.register(FavoriteRestaurant)
class FavoriteRestaurantAdmin(admin.ModelAdmin):
    list_display = ("user", "restaurant", "created_at")


@admin.register(FavoriteProduct)
class FavoriteProductAdmin(admin.ModelAdmin):
    list_display = ("user", "product", "created_at")
