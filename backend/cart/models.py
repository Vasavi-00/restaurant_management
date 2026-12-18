from decimal import Decimal, ROUND_HALF_UP
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from coupons.models import Coupon
from products.models import Product
from restaurants.models import Restaurant


class Cart(models.Model):
    """Customer shopping cart scoped to a single restaurant at a time."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cart",
    )
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="active_carts",
    )
    coupon = models.ForeignKey(
        Coupon,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="carts",
    )
    updated_at = models.DateTimeField(auto_now=True)

    def calculate_totals(self) -> dict:
        """Compute all monetary figures strictly from current database product prices."""
        items = list(self.items.select_related("product", "product__restaurant"))
        subtotal = Decimal("0.00")
        total_items = 0

        for item in items:
            if item.product.is_available:
                unit_price = item.product.effective_price
                subtotal += unit_price * item.quantity
                total_items += item.quantity

        subtotal = subtotal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        discount_amount = Decimal("0.00")
        coupon_error = None

        if self.coupon is not None and total_items > 0:
            try:
                discount_amount = self.coupon.calculate_discount(
                    subtotal, restaurant=self.restaurant
                )
            except ValidationError as exc:
                coupon_error = exc.messages[0] if exc.messages else str(exc)
                discount_amount = Decimal("0.00")

        taxable_amount = max(subtotal - discount_amount, Decimal("0.00"))
        try:
            from platform_ops.models import PlatformSettings

            ps = PlatformSettings.get_solo()
            tax_rate = ps.gst_percentage
            configured_platform_fee = ps.platform_fee
        except Exception:
            tax_rate = Decimal(str(getattr(settings, "TAX_RATE_PERCENT", "5.00")))
            configured_platform_fee = Decimal(str(getattr(settings, "PLATFORM_FEE_AMOUNT", "5.00")))

        tax_amount = (
            (taxable_amount * tax_rate / Decimal("100")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            if total_items > 0
            else Decimal("0.00")
        )

        delivery_fee = (
            self.restaurant.delivery_fee
            if (self.restaurant is not None and total_items > 0)
            else Decimal("0.00")
        )
        platform_fee = (
            configured_platform_fee if total_items > 0 else Decimal("0.00")
        )

        final_total = (
            taxable_amount + tax_amount + delivery_fee + platform_fee
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        return {
            "total_items": total_items,
            "subtotal": subtotal,
            "discount_amount": discount_amount,
            "tax_amount": tax_amount,
            "delivery_fee": delivery_fee,
            "platform_fee": platform_fee,
            "final_total": final_total,
            "coupon_error": coupon_error,
        }

    def __str__(self):
        return f"Cart({self.user.username})"


class CartItem(models.Model):
    """Line item inside a customer's shopping cart."""

    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="cart_items",
    )
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(25)],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "product"],
                name="unique_product_per_cart",
            )
        ]

    @property
    def unit_price(self) -> Decimal:
        return self.product.effective_price

    @property
    def item_subtotal(self) -> Decimal:
        return (self.unit_price * self.quantity).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    def __str__(self):
        return f"{self.quantity}x {self.product.name}"
