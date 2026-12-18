import uuid
from decimal import Decimal, ROUND_HALF_UP
from django.conf import settings
from django.db import models
from django.utils import timezone

from addresses.models import Address
from coupons.models import Coupon
from products.models import Product
from restaurants.models import Restaurant


class Order(models.Model):
    """Customer order with immutable price/address snapshots and lifecycle state."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Order Placed"
        CONFIRMED = "CONFIRMED", "Restaurant Accepted"
        PREPARING = "PREPARING", "Preparing Food"
        READY_FOR_PICKUP = "READY_FOR_PICKUP", "Ready for Pickup"
        DELIVERY_ASSIGNED = "DELIVERY_ASSIGNED", "Delivery Partner Assigned"
        PICKED_UP = "PICKED_UP", "Picked Up"
        OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY", "Out for Delivery"
        DELIVERED = "DELIVERED", "Delivered"
        CANCELLED = "CANCELLED", "Cancelled"
        REJECTED = "REJECTED", "Rejected"
        FAILED = "FAILED", "Delivery Failed"

    class PaymentMethod(models.TextChoices):
        COD = "COD", "Cash on Delivery"
        RAZORPAY = "RAZORPAY", "Online Payment (Razorpay)"

    class PaymentStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PAID = "PAID", "Paid"
        FAILED = "FAILED", "Failed"
        REFUNDED = "REFUNDED", "Refunded"

    CANCELLABLE_STATUSES = {Status.PENDING, Status.CONFIRMED}

    ALLOWED_TRANSITIONS = {
        Status.PENDING: {Status.CONFIRMED, Status.REJECTED, Status.CANCELLED},
        Status.CONFIRMED: {Status.PREPARING, Status.CANCELLED, Status.REJECTED},
        Status.PREPARING: {Status.READY_FOR_PICKUP},
        Status.READY_FOR_PICKUP: {Status.DELIVERY_ASSIGNED, Status.PICKED_UP},
        Status.DELIVERY_ASSIGNED: {Status.PICKED_UP, Status.FAILED},
        Status.PICKED_UP: {Status.OUT_FOR_DELIVERY, Status.DELIVERED, Status.FAILED},
        Status.OUT_FOR_DELIVERY: {Status.DELIVERED, Status.FAILED},
        Status.DELIVERED: set(),
        Status.CANCELLED: set(),
        Status.REJECTED: set(),
        Status.FAILED: set(),
    }

    order_number = models.CharField(max_length=40, unique=True, db_index=True, blank=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders",
    )
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    delivery_partner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_deliveries",
    )
    delivery_address = models.ForeignKey(
        Address,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    delivery_address_snapshot = models.JSONField(default=dict)
    delivery_instructions = models.CharField(max_length=255, blank=True)

    coupon = models.ForeignKey(
        Coupon,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    coupon_code = models.CharField(max_length=40, blank=True)

    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    discount_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    tax_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    delivery_fee = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    platform_fee = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    final_total = models.DecimalField(max_digits=10, decimal_places=2)

    commission_rate_snapshot = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    commission_amount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    restaurant_earning = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.COD,
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        db_index=True,
    )
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    cancellation_reason = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)
    estimated_delivery_minutes = models.PositiveIntegerField(default=30)
    idempotency_key = models.CharField(max_length=80, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["customer", "status"]),
            models.Index(fields=["restaurant", "status"]),
            models.Index(fields=["delivery_partner", "status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["customer", "idempotency_key"],
                condition=models.Q(idempotency_key__isnull=False),
                name="unique_order_idempotency_per_customer",
            )
        ]

    def save(self, *args, **kwargs):
        if not self.order_number:
            stamp = timezone.now().strftime("%Y%m%d")
            suffix = uuid.uuid4().hex[:6].upper()
            self.order_number = f"ZES-{stamp}-{suffix}"
        super().save(*args, **kwargs)

    @property
    def can_cancel(self) -> bool:
        return self.status in self.CANCELLABLE_STATUSES

    def can_transition_to(self, target_status: str) -> bool:
        return target_status in self.ALLOWED_TRANSITIONS.get(self.status, set())

    @property
    def effective_commission_rate(self) -> Decimal:
        if self.commission_rate_snapshot is not None:
            return self.commission_rate_snapshot
        return self.restaurant.commission_percentage or Decimal("15.00")

    @property
    def effective_commission_amount(self) -> Decimal:
        if self.commission_amount is not None:
            return self.commission_amount
        return (self.subtotal * self.effective_commission_rate / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    @property
    def effective_restaurant_earning(self) -> Decimal:
        if self.restaurant_earning is not None:
            return self.restaurant_earning
        return max(self.subtotal - self.effective_commission_amount, Decimal("0.00"))

    def __str__(self):
        return f"{self.order_number} ({self.status})"


class OrderItem(models.Model):
    """Line item snapshot preserving product name & unit price at purchase time."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )
    product_name_snapshot = models.CharField(max_length=150)
    dietary_type_snapshot = models.CharField(max_length=20, default="VEG")
    unit_price_snapshot = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()
    item_subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity}x {self.product_name_snapshot} ({self.order.order_number})"


class OrderStatusHistory(models.Model):
    """Audit trail of every order status change with actor and timestamp."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    status = models.CharField(max_length=30, choices=Order.Status.choices)
    note = models.CharField(max_length=255, blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_status_changes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name_plural = "Order Status Histories"

    def __str__(self):
        return f"{self.order.order_number} -> {self.status}"
