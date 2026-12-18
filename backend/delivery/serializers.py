from django.contrib.auth import get_user_model
from rest_framework import serializers

from accounts.models import DeliveryPartnerProfile
from config.validators import validate_uploaded_document, validate_uploaded_image
from .models import DeliveryAssignment, DeliverySupportTicket


User = get_user_model()


class DeliveryAssignmentSerializer(serializers.ModelSerializer):
    """Serializer for delivery partner assignments, pickup/delivery details, and earnings."""

    order_number = serializers.CharField(source="order.order_number", read_only=True)
    order_status = serializers.CharField(source="order.status", read_only=True)
    order_total = serializers.DecimalField(
        source="order.final_total", max_digits=10, decimal_places=2, read_only=True
    )
    payment_method = serializers.CharField(source="order.payment_method", read_only=True)
    payment_status = serializers.CharField(source="order.payment_status", read_only=True)
    delivery_instructions = serializers.CharField(
        source="order.delivery_instructions", read_only=True
    )
    estimated_delivery_minutes = serializers.IntegerField(
        source="order.estimated_delivery_minutes", read_only=True
    )

    restaurant_name = serializers.CharField(source="order.restaurant.name", read_only=True)
    restaurant_address = serializers.SerializerMethodField()
    restaurant_phone = serializers.CharField(
        source="order.restaurant.contact_number", read_only=True
    )
    restaurant_lat = serializers.DecimalField(
        source="order.restaurant.latitude",
        max_digits=9,
        decimal_places=6,
        read_only=True,
    )
    restaurant_lng = serializers.DecimalField(
        source="order.restaurant.longitude",
        max_digits=9,
        decimal_places=6,
        read_only=True,
    )

    customer_delivery_info = serializers.SerializerMethodField()
    items_summary = serializers.SerializerMethodField()
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = DeliveryAssignment
        fields = [
            "id",
            "order",
            "order_number",
            "order_status",
            "order_total",
            "payment_method",
            "payment_status",
            "delivery_instructions",
            "estimated_delivery_minutes",
            "restaurant_name",
            "restaurant_address",
            "restaurant_phone",
            "restaurant_lat",
            "restaurant_lng",
            "customer_delivery_info",
            "items_summary",
            "status",
            "estimated_distance_km",
            "delivery_fee_earning",
            "incentive_amount",
            "deduction_amount",
            "total_earning",
            "settlement_status",
            "settled_at",
            "assigned_at",
            "expires_at",
            "is_expired",
            "accepted_at",
            "arrived_at",
            "picked_up_at",
            "delivered_at",
            "rejection_reason",
            "failure_reason",
            "notes",
        ]
        # Never expose pickup_otp or delivery_otp directly to delivery partner
        # (Restaurant Partner sees pickup_otp; Customer sees delivery_otp).

    def get_restaurant_address(self, obj):
        r = obj.order.restaurant
        return f"{r.address}, {r.area}, {r.city}, {r.state} {r.postal_code}".strip()

    def get_customer_delivery_info(self, obj):
        snap = obj.order.delivery_address_snapshot or {}
        # Expose only delivery-necessary details; hide full contact on completed/rejected historical items
        is_active_stage = obj.status in DeliveryAssignment.IN_PROGRESS_ACCEPTED_STATUSES
        return {
            "recipient_name": snap.get("full_name", ""),
            "phone": snap.get("phone", "") if is_active_stage else "",
            "area": snap.get("area", ""),
            "city": snap.get("city", ""),
            "formatted_address": (
                snap.get("formatted_address", "")
                if is_active_stage
                else f"{snap.get('area', '')}, {snap.get('city', '')}".strip(", ")
            ),
        }

    def get_items_summary(self, obj):
        return [
            {
                "name": item.product_name_snapshot,
                "quantity": item.quantity,
                "dietary_type": item.dietary_type_snapshot,
            }
            for item in obj.order.items.all()
        ]


class DeliveryPartnerSelfProfileSerializer(serializers.ModelSerializer):
    """Full delivery partner KYC, vehicle, bank & profile serializer with re-verification guard."""

    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", required=False)
    last_name = serializers.CharField(source="user.last_name", required=False)
    phone = serializers.CharField(source="user.phone", required=False)

    SENSITIVE_KYC_FIELDS = {
        "license_number",
        "license_document",
        "id_document_type",
        "id_document_number",
        "id_document",
        "bank_account_number",
        "bank_ifsc_code",
    }

    class Meta:
        model = DeliveryPartnerProfile
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "phone",
            "profile_photo",
            "date_of_birth",
            "residential_address",
            "city",
            "vehicle_type",
            "vehicle_number",
            "license_number",
            "license_document",
            "id_document_type",
            "id_document_number",
            "id_document",
            "bank_account_holder",
            "bank_account_number",
            "bank_ifsc_code",
            "bank_name",
            "is_online",
            "is_verified",
            "verification_status",
            "verification_notes",
            "last_latitude",
            "last_longitude",
            "last_location_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "username",
            "email",
            "is_online",
            "is_verified",
            "verification_status",
            "verification_notes",
            "last_latitude",
            "last_longitude",
            "last_location_at",
            "updated_at",
        ]

    def validate_profile_photo(self, value):
        validate_uploaded_image(value)
        return value

    def validate_id_document(self, value):
        validate_uploaded_document(value)
        return value

    def validate_license_document(self, value):
        validate_uploaded_document(value)
        return value

    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        if user_data:
            for field in ("first_name", "last_name", "phone"):
                if field in user_data:
                    setattr(instance.user, field, user_data[field].strip())
            instance.user.save(update_fields=["first_name", "last_name", "phone"])

        sensitive_changed = False
        if instance.verification_status == DeliveryPartnerProfile.VerificationStatus.APPROVED:
            for field in self.SENSITIVE_KYC_FIELDS:
                if field in validated_data and validated_data[field] != getattr(instance, field):
                    sensitive_changed = True
                    break

        updated = super().update(instance, validated_data)
        if sensitive_changed or (
            instance.verification_status == DeliveryPartnerProfile.VerificationStatus.DOCS_REQUESTED
            and any(k in validated_data for k in self.SENSITIVE_KYC_FIELDS)
        ):
            updated.verification_status = DeliveryPartnerProfile.VerificationStatus.PENDING
            updated.is_online = False
            updated.save()
        return updated


class AssignmentRespondSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["ACCEPT", "REJECT"])
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class AssignmentStageSerializer(serializers.Serializer):
    stage = serializers.ChoiceField(
        choices=[
            DeliveryAssignment.Status.ARRIVED_AT_RESTAURANT,
            DeliveryAssignment.Status.PICKED_UP,
            DeliveryAssignment.Status.OUT_FOR_DELIVERY,
            DeliveryAssignment.Status.DELIVERED,
            DeliveryAssignment.Status.FAILED,
        ]
    )
    otp = serializers.CharField(max_length=10, required=False, allow_blank=True, default="")
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    notes = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")


class LocationUpdateSerializer(serializers.Serializer):
    latitude = serializers.DecimalField(max_digits=9, decimal_places=6)
    longitude = serializers.DecimalField(max_digits=9, decimal_places=6)


class DeliverySupportTicketSerializer(serializers.ModelSerializer):
    partner_username = serializers.CharField(
        source="delivery_partner.username", read_only=True
    )
    order_number = serializers.CharField(
        source="assignment.order.order_number", read_only=True, default=None
    )

    class Meta:
        model = DeliverySupportTicket
        fields = [
            "id",
            "partner_username",
            "assignment",
            "order_number",
            "category",
            "subject",
            "description",
            "status",
            "admin_response",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "partner_username",
            "order_number",
            "status",
            "admin_response",
            "created_at",
            "updated_at",
        ]

    def validate_assignment(self, value):
        request = self.context.get("request")
        if value is not None and request is not None and value.delivery_partner_id != request.user.id:
            raise serializers.ValidationError("You can only link your own delivery assignments.")
        return value


class AdminApplicationReviewSerializer(serializers.Serializer):
    verification_status = serializers.ChoiceField(
        choices=DeliveryPartnerProfile.VerificationStatus.choices
    )
    verification_notes = serializers.CharField(
        max_length=500, required=False, allow_blank=True, default=""
    )
    is_active = serializers.BooleanField(required=False)


class AdminDeliveryApplicationSerializer(serializers.ModelSerializer):
    """Admin view of delivery partner applications and uploaded KYC documents."""

    user_id = serializers.IntegerField(source="user.id", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True)
    is_active = serializers.BooleanField(source="user.is_active", read_only=True)
    date_joined = serializers.DateTimeField(source="user.date_joined", read_only=True)

    class Meta:
        model = DeliveryPartnerProfile
        fields = [
            "id",
            "user_id",
            "username",
            "email",
            "first_name",
            "last_name",
            "phone",
            "is_active",
            "date_joined",
            "profile_photo",
            "date_of_birth",
            "residential_address",
            "city",
            "vehicle_type",
            "vehicle_number",
            "license_number",
            "license_document",
            "id_document_type",
            "id_document_number",
            "id_document",
            "bank_account_holder",
            "bank_account_number",
            "bank_ifsc_code",
            "bank_name",
            "is_online",
            "is_verified",
            "verification_status",
            "verification_notes",
        ]
