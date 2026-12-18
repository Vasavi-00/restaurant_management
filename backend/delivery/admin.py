from django.contrib import admin

from .models import DeliveryAssignment, DeliverySupportTicket


@admin.register(DeliveryAssignment)
class DeliveryAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        "order",
        "delivery_partner",
        "status",
        "total_earning",
        "settlement_status",
        "assigned_at",
        "delivered_at",
    )
    list_filter = ("status", "settlement_status")
    search_fields = ("order__order_number", "delivery_partner__username")


@admin.register(DeliverySupportTicket)
class DeliverySupportTicketAdmin(admin.ModelAdmin):
    list_display = ("subject", "delivery_partner", "category", "status", "created_at")
    list_filter = ("category", "status")
    search_fields = ("subject", "delivery_partner__username", "description")
