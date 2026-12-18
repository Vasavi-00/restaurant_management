from rest_framework import serializers

from config.validators import validate_uploaded_document, validate_uploaded_image
from .models import Restaurant


class RestaurantPublicSerializer(serializers.ModelSerializer):
    """Public serializer for restaurant discovery and restaurant detail views."""

    cuisine_list = serializers.ReadOnlyField()

    class Meta:
        model = Restaurant
        fields = [
            "id",
            "name",
            "slug",
            "tagline",
            "description",
            "cuisine_types",
            "cuisine_list",
            "logo",
            "cover_image",
            "address",
            "area",
            "city",
            "state",
            "postal_code",
            "latitude",
            "longitude",
            "contact_number",
            "email",
            "opening_time",
            "closing_time",
            "is_open",
            "is_active",
            "is_delivery_available",
            "is_featured",
            "estimated_delivery_minutes",
            "minimum_order_amount",
            "delivery_fee",
            "average_cost_for_two",
            "rating",
            "total_ratings",
            "created_at",
        ]


class RestaurantPartnerSerializer(serializers.ModelSerializer):
    """Serializer for Restaurant Partners managing their own restaurant."""

    cuisine_list = serializers.ReadOnlyField()

    class Meta:
        model = Restaurant
        fields = [
            "id",
            "name",
            "slug",
            "tagline",
            "description",
            "cuisine_types",
            "cuisine_list",
            "logo",
            "cover_image",
            "address",
            "area",
            "city",
            "state",
            "postal_code",
            "latitude",
            "longitude",
            "contact_number",
            "email",
            "opening_time",
            "closing_time",
            "is_open",
            "is_delivery_available",
            "estimated_delivery_minutes",
            "minimum_order_amount",
            "delivery_fee",
            "average_cost_for_two",
            "approval_status",
            "fssai_license_number",
            "gst_number",
            "verification_document",
            "verification_notes",
            "rejection_reason",
            "commission_percentage",
            "rating",
            "total_ratings",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "slug",
            "approval_status",
            "verification_notes",
            "rejection_reason",
            "commission_percentage",
            "rating",
            "total_ratings",
            "created_at",
            "updated_at",
        ]

    def validate_logo(self, value):
        validate_uploaded_image(value)
        return value

    def validate_verification_document(self, value):
        validate_uploaded_document(value)
        return value

    def validate_cover_image(self, value):
        validate_uploaded_image(value)
        return value

    def validate_cuisine_types(self, value):
        cleaned = ", ".join(item.strip() for item in value.split(",") if item.strip())
        if not cleaned:
            raise serializers.ValidationError("Please enter at least one cuisine type.")
        return cleaned

    def validate(self, attrs):
        opening = attrs.get("opening_time", getattr(self.instance, "opening_time", None))
        closing = attrs.get("closing_time", getattr(self.instance, "closing_time", None))
        if opening and closing and opening == closing:
            raise serializers.ValidationError(
                {"closing_time": "Closing time must be different from opening time."}
            )
        return attrs


class RestaurantAdminSerializer(RestaurantPartnerSerializer):
    """Platform Admin serializer with full control over approval, featured, active, and commission."""

    owner_username = serializers.CharField(source="owner.username", read_only=True)
    owner_email = serializers.EmailField(source="owner.email", read_only=True)
    owner_phone = serializers.CharField(source="owner.phone", read_only=True)

    class Meta(RestaurantPartnerSerializer.Meta):
        fields = RestaurantPartnerSerializer.Meta.fields + [
            "is_active",
            "is_featured",
            "owner",
            "owner_username",
            "owner_email",
            "owner_phone",
        ]
        read_only_fields = [
            "id",
            "rating",
            "total_ratings",
            "owner_username",
            "owner_email",
            "owner_phone",
            "created_at",
            "updated_at",
        ]
