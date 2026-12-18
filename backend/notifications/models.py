from django.conf import settings
from django.db import models

from orders.models import Order


class Notification(models.Model):
    """In-app notifications for customers and platform actors."""

    class EventType(models.TextChoices):
        WELCOME = "WELCOME", "Welcome"
        ORDER_PLACED = "ORDER_PLACED", "Order Placed"
        ORDER_CONFIRMED = "ORDER_CONFIRMED", "Order Confirmed"
        ORDER_REJECTED = "ORDER_REJECTED", "Order Rejected"
        ORDER_PREPARING = "ORDER_PREPARING", "Preparing Food"
        ORDER_READY = "ORDER_READY", "Ready for Pickup"
        DELIVERY_ASSIGNED = "DELIVERY_ASSIGNED", "Delivery Partner Assigned"
        ORDER_PICKED_UP = "ORDER_PICKED_UP", "Order Picked Up"
        OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY", "Out for Delivery"
        ORDER_DELIVERED = "ORDER_DELIVERED", "Order Delivered"
        ORDER_CANCELLED = "ORDER_CANCELLED", "Order Cancelled & Refund"
        DELIVERY_VERIFICATION = "DELIVERY_VERIFICATION", "Delivery Verification Update"
        DELIVERY_TASK = "DELIVERY_TASK", "New Delivery Task"
        DELIVERY_EARNINGS = "DELIVERY_EARNINGS", "Earnings & Settlement Update"
        ANNOUNCEMENT = "ANNOUNCEMENT", "Platform Announcement"
        SUPPORT_UPDATE = "SUPPORT_UPDATE", "Support Ticket Update"
        RESTAURANT_STATUS = "RESTAURANT_STATUS", "Restaurant Status Update"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    event_type = models.CharField(
        max_length=30,
        choices=EventType.choices,
        default=EventType.ORDER_PLACED,
    )
    title = models.CharField(max_length=150)
    message = models.TextField()
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read"]),
        ]

    def __str__(self):
        return f"{self.user.username}: {self.title}"
