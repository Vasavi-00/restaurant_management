import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from config.validators import validate_uploaded_image
from orders.models import Order
from restaurants.models import Restaurant


class PlatformSettings(models.Model):
    """Singleton marketplace settings managed by Platform Admins."""

    platform_name = models.CharField(max_length=100, default="Zestora")
    logo = models.ImageField(
        upload_to="platform/logos/",
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )
    support_email = models.EmailField(default="support@zestora.app")
    support_phone = models.CharField(max_length=30, default="+91-80-4000-2026")
    default_commission_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("15.00"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("50.00"))],
    )
    base_delivery_fee = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal("30.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    free_delivery_min_order = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("499.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    gst_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("5.00"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("30.00"))],
    )
    platform_fee = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal("5.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    cancellation_window_minutes = models.PositiveIntegerField(
        default=5, validators=[MinValueValidator(0), MaxValueValidator(60)]
    )
    cancellation_policy_text = models.TextField(
        default=(
            "Orders can be cancelled before the restaurant begins preparing food. "
            "Prepaid cancelled orders are refunded automatically to the original payment source."
        )
    )
    allow_cod = models.BooleanField(default=True)
    allow_online_payment = models.BooleanField(default=True)
    delivery_assignment_timeout_minutes = models.PositiveIntegerField(
        default=10, validators=[MinValueValidator(2), MaxValueValidator(60)]
    )
    terms_and_conditions = models.TextField(
        default="By ordering on Zestora, customers, partners, and riders agree to fair service guidelines."
    )
    privacy_policy = models.TextField(
        default="Zestora protects personal contact and delivery address data strictly for order fulfillment."
    )

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="platform_settings_updates",
    )
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return f"Platform Settings ({self.platform_name})"


class PlatformSettingHistory(models.Model):
    """Audit trail of configuration changes to PlatformSettings."""

    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="platform_setting_history",
    )
    changes = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class AuditLog(models.Model):
    """Immutable audit log of sensitive administrative actions across the marketplace."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="admin_audit_logs",
    )
    action = models.CharField(max_length=80, db_index=True)
    target_type = models.CharField(max_length=60, db_index=True)
    target_id = models.CharField(max_length=80, blank=True)
    description = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["target_type", "action"]),
        ]

    def __str__(self):
        return f"[{self.action}] {self.target_type}:{self.target_id}"


class SupportTicket(models.Model):
    """Centralized complaints and support tickets across Customers, Restaurants, and Delivery Partners."""

    class Category(models.TextChoices):
        ORDER_ISSUE = "ORDER_ISSUE", "Order Issue / Missing Item"
        PAYMENT_REFUND = "PAYMENT_REFUND", "Payment & Refund"
        DELIVERY_ISSUE = "DELIVERY_ISSUE", "Late / Delivery Issue"
        RESTAURANT_COMPLAINT = "RESTAURANT_COMPLAINT", "Restaurant / Food Quality"
        ACCOUNT_ISSUE = "ACCOUNT_ISSUE", "Account / Verification"
        OTHER = "OTHER", "Other Inquiry"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        WAITING_FOR_RESPONSE = "WAITING_FOR_RESPONSE", "Waiting for Response"
        RESOLVED = "RESOLVED", "Resolved"
        CLOSED = "CLOSED", "Closed"

    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        URGENT = "URGENT", "Urgent"

    ticket_number = models.CharField(max_length=40, unique=True, db_index=True, blank=True)
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="support_tickets",
    )
    reporter_role = models.CharField(max_length=20, db_index=True)
    related_order = models.ForeignKey(
        Order,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="support_tickets",
    )
    related_restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="support_tickets",
    )
    category = models.CharField(
        max_length=30,
        choices=Category.choices,
        default=Category.OTHER,
        db_index=True,
    )
    subject = models.CharField(max_length=160)
    description = models.TextField()
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_support_tickets",
    )
    internal_notes = models.TextField(blank=True)
    resolution_note = models.TextField(blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.ticket_number:
            stamp = timezone.now().strftime("%Y%m%d")
            suffix = uuid.uuid4().hex[:5].upper()
            self.ticket_number = f"TKT-{stamp}-{suffix}"
        if not self.reporter_role and self.reporter_id:
            self.reporter_role = self.reporter.role
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ticket_number} ({self.status}) - {self.subject}"


class CommissionHistory(models.Model):
    """Audit trail whenever a restaurant's commission percentage is changed."""

    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        related_name="commission_history",
    )
    previous_rate = models.DecimalField(max_digits=5, decimal_places=2)
    new_rate = models.DecimalField(max_digits=5, decimal_places=2)
    reason = models.CharField(max_length=255, blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="commission_changes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class RestaurantSettlement(models.Model):
    """Financial payout batch settling eligible delivered orders to a restaurant partner."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending Payout"
        SETTLED = "SETTLED", "Settled"

    settlement_reference = models.CharField(max_length=40, unique=True, blank=True)
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.PROTECT,
        related_name="settlements",
    )
    orders_count = models.PositiveIntegerField(default=0)
    gross_sales = models.DecimalField(max_digits=12, decimal_places=2)
    commission_deducted = models.DecimalField(max_digits=12, decimal_places=2)
    net_payable = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    payout_notes = models.CharField(max_length=255, blank=True)
    settled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_restaurant_settlements",
    )
    settled_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.settlement_reference:
            stamp = timezone.now().strftime("%Y%m%d")
            suffix = uuid.uuid4().hex[:5].upper()
            self.settlement_reference = f"STL-{stamp}-{suffix}"
        super().save(*args, **kwargs)


class SettlementOrder(models.Model):
    """Schema-level guard ensuring each order can only be settled once."""

    order = models.OneToOneField(
        Order,
        on_delete=models.PROTECT,
        related_name="settlement_link",
    )
    settlement = models.ForeignKey(
        RestaurantSettlement,
        on_delete=models.CASCADE,
        related_name="settlement_orders",
    )
