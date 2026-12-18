from rest_framework import serializers

from config.validators import validate_uploaded_image
from .models import Category


class CategoryPublicSerializer(serializers.ModelSerializer):
    """Public serializer for active food categories."""

    product_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "image",
            "display_order",
            "product_count",
        ]


class CategoryAdminSerializer(serializers.ModelSerializer):
    """Admin serializer for creating, updating, and toggling food categories."""

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "image",
            "display_order",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_image(self, value):
        validate_uploaded_image(value)
        return value

    def validate_name(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Category name cannot be empty.")
        return cleaned
