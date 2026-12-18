from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for customer and staff in-app notifications."""

    order_number = serializers.CharField(
        source="order.order_number", read_only=True, default=None
    )

    class Meta:
        model = Notification
        fields = [
            "id",
            "order",
            "order_number",
            "event_type",
            "title",
            "message",
            "is_read",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "order",
            "order_number",
            "event_type",
            "title",
            "message",
            "created_at",
        ]
