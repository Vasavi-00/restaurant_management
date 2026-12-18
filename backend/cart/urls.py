from django.urls import path

from .views import (
    CartAddItemView,
    CartApplyCouponView,
    CartClearView,
    CartDetailView,
    CartItemDetailView,
    CartRemoveCouponView,
)


urlpatterns = [
    path("", CartDetailView.as_view(), name="cart_detail"),
    path("items/", CartAddItemView.as_view(), name="cart_add_item"),
    path("items/<int:item_id>/", CartItemDetailView.as_view(), name="cart_item_detail"),
    path("apply-coupon/", CartApplyCouponView.as_view(), name="cart_apply_coupon"),
    path("remove-coupon/", CartRemoveCouponView.as_view(), name="cart_remove_coupon"),
    path("clear/", CartClearView.as_view(), name="cart_clear"),
]
