from decimal import Decimal, ROUND_HALF_UP
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from restaurants.models import Restaurant


class Coupon(models.Model):
    """Discount coupon usable on platform-wide or restaurant-specific orders."""

    class DiscountType(models.TextChoices):
        PERCENTAGE = "PERCENTAGE", "Percentage"
        FIXED = "FIXED", "Fixed Amount"

    code = models.CharField(max_length=40, unique=True, db_index=True)
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="coupons",
        help_text="Leave blank for a platform-wide offer.",
    )
    discount_type = models.CharField(
        max_length=20,
        choices=DiscountType.choices,
        default=DiscountType.PERCENTAGE,
    )
    discount_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    max_discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    min_order_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    valid_from = models.DateTimeField(default=timezone.now)
    valid_until = models.DateTimeField(null=True, blank=True)
    usage_limit = models.PositiveIntegerField(null=True, blank=True)
    used_count = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["code", "is_active"]),
        ]

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def validate_eligibility(self, subtotal: Decimal, restaurant: Restaurant | None = None) -> None:
        now = timezone.now()
        if not self.is_active:
            raise ValidationError("This coupon is currently inactive.")
        if self.valid_from and now < self.valid_from:
            raise ValidationError("This coupon is not active yet.")
        if self.valid_until and now > self.valid_until:
            raise ValidationError("This coupon has expired.")
        if self.usage_limit is not None and self.used_count >= self.usage_limit:
            raise ValidationError("This coupon has reached its maximum usage limit.")
        if self.restaurant_id is not None:
            if restaurant is None or restaurant.id != self.restaurant_id:
                raise ValidationError(
                    f"This coupon is valid only for {self.restaurant.name}."
                )
        if subtotal < self.min_order_amount:
            raise ValidationError(
                f"Minimum order amount of ₹{self.min_order_amount} required for code {self.code}."
            )

    def calculate_discount(self, subtotal: Decimal, restaurant: Restaurant | None = None) -> Decimal:
        self.validate_eligibility(subtotal, restaurant=restaurant)
        if subtotal <= Decimal("0.00"):
            return Decimal("0.00")

        if self.discount_type == self.DiscountType.PERCENTAGE:
            discount = (subtotal * self.discount_value / Decimal("100")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            if self.max_discount_amount is not None:
                discount = min(discount, self.max_discount_amount)
        else:
            discount = self.discount_value

        return min(discount, subtotal).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def __str__(self):
        return f"{self.code} ({self.title})"
