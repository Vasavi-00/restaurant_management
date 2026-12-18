from django.urls import path

from .views import (
    AdminAssignDeliveryView,
    AdminOrderListView,
    AdminOrderOverrideStatusView,
    CheckoutView,
    CustomerOrderCancelView,
    CustomerOrderDetailView,
    CustomerOrderListView,
    DeliveryOrderListView,
    DeliveryOrderStatusUpdateView,
    PartnerOrderListView,
    PartnerOrderStatusUpdateView,
)


urlpatterns = [
    path("", CustomerOrderListView.as_view(), name="customer_order_list"),
    path("checkout/", CheckoutView.as_view(), name="order_checkout"),
    path("partner/", PartnerOrderListView.as_view(), name="partner_order_list"),
    path(
        "partner/<str:order_number>/status/",
        PartnerOrderStatusUpdateView.as_view(),
        name="partner_order_status",
    ),
    path("delivery/", DeliveryOrderListView.as_view(), name="delivery_order_list"),
    path(
        "delivery/<str:order_number>/status/",
        DeliveryOrderStatusUpdateView.as_view(),
        name="delivery_order_status",
    ),
    path("admin/all/", AdminOrderListView.as_view(), name="admin_order_list"),
    path(
        "admin/<str:order_number>/status/",
        AdminOrderOverrideStatusView.as_view(),
        name="admin_order_override_status",
    ),
    path(
        "admin/<str:order_number>/assign-delivery/",
        AdminAssignDeliveryView.as_view(),
        name="admin_assign_delivery",
    ),
    path(
        "<str:order_number>/cancel/",
        CustomerOrderCancelView.as_view(),
        name="customer_order_cancel",
    ),
    path(
        "<str:order_number>/",
        CustomerOrderDetailView.as_view(),
        name="customer_order_detail",
    ),
]
