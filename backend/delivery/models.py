import random
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from orders.models import Order


def _generate_4_digit_otp() -> str:
    return f"{random.randint(1000, 9999)}"


def calculate_delivery_earning(order: Order) -> tuple[Decimal, Decimal]:
    """Calculate genuine backend delivery fee earning and incentive from order figures."""
    base = max(order.delivery_fee or Decimal("0.00"), Decimal("30.00"))
    incentive = Decimal("15.00") if (order.final_total or Decimal("0.00")) >= Decimal("500.00") else Decimal("0.00")
    return base, incentive


class DeliveryAssignment(models.Model):
    """Tracks every delivery assignment, stage timestamps, OTPs, and backend-computed earnings."""

    class Status(models.TextChoices):
        ASSIGNED = "ASSIGNED", "Assigned"
        ACCEPTED = "ACCEPTED", "Accepted"
        ARRIVED_AT_RESTAURANT = "ARRIVED_AT_RESTAURANT", "Arrived at Restaurant"
        PICKED_UP = "PICKED_UP", "Picked Up"
        OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY", "Out for Delivery"
        DELIVERED = "DELIVERED", "Delivered"
        REJECTED = "REJECTED", "Assignment Rejected"
        EXPIRED = "EXPIRED", "Assignment Expired"
        FAILED = "FAILED", "Delivery Failed"
        CANCELLED = "CANCELLED", "Delivery Cancelled"
        REASSIGNED = "REASSIGNED", "Reassigned"

    class SettlementStatus(models.TextChoices):
        PENDING = "PENDING", "Pending Settlement"
        SETTLED = "SETTLED", "Settled"

    ACTIVE_STATUSES = {
        Status.ASSIGNED,
        Status.ACCEPTED,
        Status.ARRIVED_AT_RESTAURANT,
        Status.PICKED_UP,
        Status.OUT_FOR_DELIVERY,
    }

    IN_PROGRESS_ACCEPTED_STATUSES = {
        Status.ACCEPTED,
        Status.ARRIVED_AT_RESTAURANT,
        Status.PICKED_UP,
        Status.OUT_FOR_DELIVERY,
    }

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="delivery_assignments",
    )
    delivery_partner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="delivery_assignments",
    )
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.ASSIGNED,
        db_index=True,
    )

    pickup_otp = models.CharField(max_length=6, default=_generate_4_digit_otp)
    delivery_otp = models.CharField(max_length=6, default=_generate_4_digit_otp)

    estimated_distance_km = models.DecimalField(
        max_digits=6, decimal_places=2, null=True, blank=True
    )

    # Earnings (computed exclusively on backend)
    delivery_fee_earning = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("30.00")
    )
    incentive_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    deduction_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    total_earning = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("30.00")
    )
    settlement_status = models.CharField(
        max_length=20,
        choices=SettlementStatus.choices,
        default=SettlementStatus.PENDING,
        db_index=True,
    )
    settled_at = models.DateTimeField(null=True, blank=True)

    assigned_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    arrived_at = models.DateTimeField(null=True, blank=True)
    picked_up_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    rejection_reason = models.CharField(max_length=255, blank=True)
    failure_reason = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-assigned_at"]
        indexes = [
            models.Index(fields=["delivery_partner", "status"]),
            models.Index(fields=["order", "status"]),
        ]

    def save(self, *args, **kwargs):
        if self.expires_at is None and not self.pk:
            self.expires_at = timezone.now() + timedelta(minutes=10)
        self.total_earning = max(
            (self.delivery_fee_earning or Decimal("0.00"))
            + (self.incentive_amount or Decimal("0.00"))
            - (self.deduction_amount or Decimal("0.00")),
            Decimal("0.00"),
        )
        super().save(*args, **kwargs)

    @property
    def is_expired(self) -> bool:
        return (
            self.status == self.Status.ASSIGNED
            and self.expires_at is not None
            and timezone.now() > self.expires_at
        )

    def __str__(self):
        return f"{self.order.order_number} -> @{self.delivery_partner.username} ({self.status})"


class DeliverySupportTicket(models.Model):
    """Support & incident tickets raised by delivery partners."""

    class Category(models.TextChoices):
        PICKUP_ISSUE = "PICKUP_ISSUE", "Restaurant Pickup Issue"
        CUSTOMER_UNAVAILABLE = "CUSTOMER_UNAVAILABLE", "Customer Unavailable"
        WRONG_ADDRESS = "WRONG_ADDRESS", "Incorrect Delivery Address"
        ACCIDENT_EMERGENCY = "ACCIDENT_EMERGENCY", "Accident or Emergency"
        EARNINGS_ISSUE = "EARNINGS_ISSUE", "Payment & Earnings Issue"
        OTHER = "OTHER", "Other Support Request"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_REVIEW = "IN_REVIEW", "In Review"
        RESOLVED = "RESOLVED", "Resolved"

    delivery_partner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="delivery_support_tickets",
    )
    assignment = models.ForeignKey(
        DeliveryAssignment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="support_tickets",
    )
    category = models.CharField(
        max_length=30,
        choices=Category.choices,
        default=Category.OTHER,
    )
    subject = models.CharField(max_length=150)
    description = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )
    admin_response = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.category}] {self.subject} (@{self.delivery_partner.username})"
