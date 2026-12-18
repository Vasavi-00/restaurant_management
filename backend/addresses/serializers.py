from rest_framework import serializers

from .models import Address


class AddressSerializer(serializers.ModelSerializer):
    """Serializer for customer saved delivery addresses."""

    formatted_address = serializers.ReadOnlyField()

    class Meta:
        model = Address
        fields = [
            "id",
            "label",
            "full_name",
            "phone",
            "house_number",
            "street",
            "area",
            "city",
            "state",
            "postal_code",
            "delivery_instructions",
            "latitude",
            "longitude",
            "is_default",
            "formatted_address",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "formatted_address", "created_at", "updated_at"]

    def validate_postal_code(self, value):
        cleaned = value.strip()
        if len(cleaned) < 4:
            raise serializers.ValidationError("Please enter a valid postal code.")
        return cleaned
