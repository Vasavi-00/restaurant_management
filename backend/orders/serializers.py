from rest_framework import serializers

from .models import Order, OrderItem, OrderStatusHistory


class OrderItemSerializer(serializers.ModelSerializer):
    """Immutable snapshot of an item inside a placed order."""

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product",
            "product_name_snapshot",
            "dietary_type_snapshot",
            "unit_price_snapshot",
            "quantity",
            "item_subtotal",
        ]


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    """Audit log entry for order status transitions."""

    changed_by_username = serializers.CharField(
        source="changed_by.username", read_only=True, default=None
    )

    class Meta:
        model = OrderStatusHistory
        fields = [
            "id",
            "status",
            "note",
            "changed_by_username",
            "created_at",
        ]


class OrderSerializer(serializers.ModelSerializer):
    """Full order serializer including items, tracking history, and partner details."""

    items = OrderItemSerializer(many=True, read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)
    restaurant_name = serializers.CharField(source="restaurant.name", read_only=True)
    restaurant_slug = serializers.CharField(source="restaurant.slug", read_only=True)
    restaurant_area = serializers.CharField(source="restaurant.area", read_only=True)
    restaurant_city = serializers.CharField(source="restaurant.city", read_only=True)
    restaurant_address = serializers.CharField(source="restaurant.address", read_only=True)
    restaurant_phone = serializers.CharField(
        source="restaurant.contact_number", read_only=True
    )
    customer_username = serializers.CharField(source="customer.username", read_only=True)
    customer_phone = serializers.CharField(source="customer.phone", read_only=True)
    delivery_partner_info = serializers.SerializerMethodField()
    can_cancel = serializers.BooleanField(read_only=True)
    commission_rate_snapshot = serializers.SerializerMethodField()
    commission_amount = serializers.SerializerMethodField()
    restaurant_earning = serializers.SerializerMethodField()
    has_review = serializers.SerializerMethodField()
    pickup_otp = serializers.SerializerMethodField()
    delivery_otp = serializers.SerializerMethodField()
    delivery_live_location = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id",
            "order_number",
            "customer",
            "customer_username",
            "customer_phone",
            "restaurant",
            "restaurant_name",
            "restaurant_slug",
            "restaurant_area",
            "restaurant_city",
            "restaurant_address",
            "restaurant_phone",
            "delivery_partner",
            "delivery_partner_info",
            "delivery_address_snapshot",
            "delivery_instructions",
            "coupon_code",
            "subtotal",
            "discount_amount",
            "tax_amount",
            "delivery_fee",
            "platform_fee",
            "final_total",
            "commission_rate_snapshot",
            "commission_amount",
            "restaurant_earning",
            "payment_method",
            "payment_status",
            "status",
            "can_cancel",
            "has_review",
            "pickup_otp",
            "delivery_otp",
            "delivery_live_location",
            "cancellation_reason",
            "rejection_reason",
            "estimated_delivery_minutes",
            "items",
            "status_history",
            "created_at",
            "updated_at",
        ]

    def get_delivery_partner_info(self, obj):
        if obj.delivery_partner is None:
            return None
        dp = obj.delivery_partner
        vehicle_type = None
        vehicle_number = None
        if hasattr(dp, "delivery_profile"):
            vehicle_type = dp.delivery_profile.vehicle_type
            vehicle_number = dp.delivery_profile.vehicle_number
        return {
            "id": dp.id,
            "name": f"{dp.first_name} {dp.last_name}".strip() or dp.username,
            "username": dp.username,
            "phone": dp.phone,
            "vehicle_type": vehicle_type,
            "vehicle_number": vehicle_number,
        }

    def get_commission_rate_snapshot(self, obj):
        return f"{obj.effective_commission_rate:.2f}"

    def get_commission_amount(self, obj):
        return f"{obj.effective_commission_amount:.2f}"

    def get_restaurant_earning(self, obj):
        return f"{obj.effective_restaurant_earning:.2f}"

    def get_has_review(self, obj):
        return hasattr(obj, "review")

    def _get_current_assignment(self, obj):
        return obj.delivery_assignments.order_by("-assigned_at").first()

    def get_pickup_otp(self, obj):
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            return None
        user = request.user
        if user.is_superuser or user.role == "ADMIN" or obj.restaurant.owner_id == user.id:
            assignment = self._get_current_assignment(obj)
            return assignment.pickup_otp if assignment else None
        return None

    def get_delivery_otp(self, obj):
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            return None
        user = request.user
        if user.is_superuser or user.role == "ADMIN" or obj.customer_id == user.id:
            assignment = self._get_current_assignment(obj)
            return assignment.delivery_otp if assignment else None
        return None

    def get_delivery_live_location(self, obj):
        if obj.delivery_partner is None or obj.status not in (
            Order.Status.DELIVERY_ASSIGNED,
            Order.Status.PICKED_UP,
            Order.Status.OUT_FOR_DELIVERY,
        ):
            return None
        dp = obj.delivery_partner
        if hasattr(dp, "delivery_profile"):
            prof = dp.delivery_profile
            if prof.last_latitude is not None and prof.last_longitude is not None:
                return {
                    "latitude": str(prof.last_latitude),
                    "longitude": str(prof.last_longitude),
                    "updated_at": prof.last_location_at,
                }
        return None


class CheckoutSerializer(serializers.Serializer):
    """Input serializer for placing an order from the customer's active cart."""

    address_id = serializers.IntegerField(min_value=1)
    payment_method = serializers.ChoiceField(
        choices=Order.PaymentMethod.choices,
        default=Order.PaymentMethod.COD,
    )
    delivery_instructions = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )
    idempotency_key = serializers.CharField(
        max_length=80, required=False, allow_blank=True, default=""
    )


class OrderCancelSerializer(serializers.Serializer):
    """Input serializer for customer order cancellation."""

    reason = serializers.CharField(max_length=300, min_length=3)


class PartnerOrderStatusSerializer(serializers.Serializer):
    """Input serializer for Restaurant Partner order status transitions."""

    status = serializers.ChoiceField(
        choices=[
            Order.Status.CONFIRMED,
            Order.Status.REJECTED,
            Order.Status.PREPARING,
            Order.Status.READY_FOR_PICKUP,
        ]
    )
    reason = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")


class DeliveryOrderStatusSerializer(serializers.Serializer):
    """Input serializer for Delivery Partner status updates."""

    status = serializers.ChoiceField(
        choices=[
            Order.Status.PICKED_UP,
            Order.Status.OUT_FOR_DELIVERY,
            Order.Status.DELIVERED,
            Order.Status.FAILED,
        ]
    )
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class AdminAssignDeliverySerializer(serializers.Serializer):
    """Input serializer for Platform Admin assigning a delivery partner to an order."""

    delivery_partner_id = serializers.IntegerField(min_value=1)
