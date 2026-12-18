from django.urls import path

from .views import (
    AdminCouponDetailView,
    AdminCouponListCreateView,
    CouponPublicListView,
)


urlpatterns = [
    path("", CouponPublicListView.as_view(), name="coupon_list"),
    path("admin/manage/", AdminCouponListCreateView.as_view(), name="admin_coupon_list_create"),
    path(
        "admin/manage/<int:pk>/",
        AdminCouponDetailView.as_view(),
        name="admin_coupon_detail",
    ),
]
