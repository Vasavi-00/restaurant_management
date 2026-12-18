from rest_framework import serializers

from products.serializers import ProductPublicSerializer
from .models import Cart, CartItem


class CartItemSerializer(serializers.ModelSerializer):
    """Serializer for an individual item in the customer's cart."""

    product = ProductPublicSerializer(read_only=True)
    unit_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )
    item_subtotal = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )

    class Meta:
        model = CartItem
        fields = [
            "id",
            "product",
            "quantity",
            "unit_price",
            "item_subtotal",
        ]


class CartSerializer(serializers.ModelSerializer):
    """Serializer returning cart items, restaurant info, coupon, and server totals."""

    items = CartItemSerializer(many=True, read_only=True)
    restaurant_summary = serializers.SerializerMethodField()
    coupon_summary = serializers.SerializerMethodField()
    totals = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = [
            "id",
            "restaurant",
            "restaurant_summary",
            "coupon",
            "coupon_summary",
            "items",
            "totals",
            "updated_at",
        ]

    def get_restaurant_summary(self, obj):
        if obj.restaurant is None:
            return None
        r = obj.restaurant
        return {
            "id": r.id,
            "name": r.name,
            "slug": r.slug,
            "area": r.area,
            "city": r.city,
            "delivery_fee": str(r.delivery_fee),
            "minimum_order_amount": str(r.minimum_order_amount),
            "estimated_delivery_minutes": r.estimated_delivery_minutes,
            "is_open": r.is_open,
        }

    def get_coupon_summary(self, obj):
        if obj.coupon is None:
            return None
        return {
            "id": obj.coupon.id,
            "code": obj.coupon.code,
            "title": obj.coupon.title,
            "discount_type": obj.coupon.discount_type,
            "discount_value": str(obj.coupon.discount_value),
        }

    def get_totals(self, obj):
        totals = obj.calculate_totals()
        return {
            "total_items": totals["total_items"],
            "subtotal": f"{totals['subtotal']:.2f}",
            "discount_amount": f"{totals['discount_amount']:.2f}",
            "tax_amount": f"{totals['tax_amount']:.2f}",
            "delivery_fee": f"{totals['delivery_fee']:.2f}",
            "platform_fee": f"{totals['platform_fee']:.2f}",
            "final_total": f"{totals['final_total']:.2f}",
            "coupon_error": totals["coupon_error"],
        }


class CartAddItemSerializer(serializers.Serializer):
    """Input serializer for adding a product to the customer's cart."""

    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, max_value=25, default=1)
    replace_cart = serializers.BooleanField(default=False)


class CartUpdateItemSerializer(serializers.Serializer):
    """Input serializer for updating quantity of a cart line item."""

    quantity = serializers.IntegerField(min_value=0, max_value=25)


class CartApplyCouponSerializer(serializers.Serializer):
    """Input serializer for applying a coupon code to the cart."""

    code = serializers.CharField(max_length=40)
