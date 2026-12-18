from django.urls import path

from .views import (
    AdminPaymentListView,
    AdminPaymentRefundView,
    CustomerPaymentHistoryView,
    PaymentConfigView,
    RazorpayCreateOrderView,
    RazorpayVerifyPaymentView,
)


urlpatterns = [
    path("config/", PaymentConfigView.as_view(), name="payment_config"),
    path("history/", CustomerPaymentHistoryView.as_view(), name="payment_history"),
    path("admin/transactions/", AdminPaymentListView.as_view(), name="admin_payment_list"),
    path(
        "admin/transactions/<int:pk>/refund/",
        AdminPaymentRefundView.as_view(),
        name="admin_payment_refund",
    ),
    path(
        "razorpay/create-order/",
        RazorpayCreateOrderView.as_view(),
        name="razorpay_create_order",
    ),
    path(
        "razorpay/verify/",
        RazorpayVerifyPaymentView.as_view(),
        name="razorpay_verify",
    ),
]
