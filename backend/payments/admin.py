from django.contrib import admin

from .models import PaymentTransaction


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = (
        "order",
        "customer",
        "payment_method",
        "amount",
        "status",
        "gateway_payment_id",
        "paid_at",
    )
    list_filter = ("payment_method", "status")
    search_fields = ("order__order_number", "gateway_order_id", "gateway_payment_id")
