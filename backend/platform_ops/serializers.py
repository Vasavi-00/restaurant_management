from rest_framework import serializers

from accounts.models import User
from .models import (
    AuditLog,
    CommissionHistory,
    PlatformSettingHistory,
    PlatformSettings,
    RestaurantSettlement,
    SupportTicket,
)


class PublicPlatformSettingsSerializer(serializers.ModelSerializer):
    """Non-sensitive platform settings exposed to public and portal frontends."""

    class Meta:
        model = PlatformSettings
        fields = [
            "platform_name",
            "logo",
            "support_email",
            "support_phone",
            "base_delivery_fee",
            "free_delivery_min_order",
            "gst_percentage",
            "platform_fee",
            "cancellation_window_minutes",
            "cancellation_policy_text",
            "allow_cod",
            "allow_online_payment",
            "terms_and_conditions",
            "privacy_policy",
            "updated_at",
        ]


class AdminPlatformSettingsSerializer(serializers.ModelSerializer):
    """Full PlatformSettings serializer for Platform Admin editing."""

    updated_by_username = serializers.CharField(
        source="updated_by.username", read_only=True, default=None
    )

    class Meta:
        model = PlatformSettings
        fields = [
            "id",
            "platform_name",
            "logo",
            "support_email",
            "support_phone",
            "default_commission_percentage",
            "base_delivery_fee",
            "free_delivery_min_order",
            "gst_percentage",
            "platform_fee",
            "cancellation_window_minutes",
            "cancellation_policy_text",
            "allow_cod",
            "allow_online_payment",
            "delivery_assignment_timeout_minutes",
            "terms_and_conditions",
            "privacy_policy",
            "updated_by_username",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_by_username", "updated_at"]


class PlatformSettingHistorySerializer(serializers.ModelSerializer):
    changed_by_username = serializers.CharField(
        source="changed_by.username", read_only=True, default="System"
    )

    class Meta:
        model = PlatformSettingHistory
        fields = ["id", "changed_by_username", "changes", "created_at"]


class AuditLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(
        source="actor.username", read_only=True, default="System"
    )

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_username",
            "action",
            "target_type",
            "target_id",
            "description",
            "metadata",
            "ip_address",
            "created_at",
        ]


class SupportTicketSerializer(serializers.ModelSerializer):
    reporter_username = serializers.CharField(source="reporter.username", read_only=True)
    reporter_email = serializers.CharField(source="reporter.email", read_only=True)
    reporter_phone = serializers.CharField(source="reporter.phone", read_only=True)
    order_number = serializers.CharField(
        source="related_order.order_number", read_only=True, default=None
    )
    restaurant_name = serializers.CharField(
        source="related_restaurant.name", read_only=True, default=None
    )
    assigned_to_username = serializers.CharField(
        source="assigned_to.username", read_only=True, default=None
    )

    class Meta:
        model = SupportTicket
        fields = [
            "id",
            "ticket_number",
            "reporter",
            "reporter_username",
            "reporter_email",
            "reporter_phone",
            "reporter_role",
            "related_order",
            "order_number",
            "related_restaurant",
            "restaurant_name",
            "category",
            "subject",
            "description",
            "status",
            "priority",
            "assigned_to",
            "assigned_to_username",
            "internal_notes",
            "resolution_note",
            "resolved_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "ticket_number",
            "reporter",
            "reporter_username",
            "reporter_email",
            "reporter_phone",
            "reporter_role",
            "order_number",
            "restaurant_name",
            "assigned_to_username",
            "resolved_at",
            "created_at",
            "updated_at",
        ]


class SupportTicketCreateSerializer(serializers.Serializer):
    category = serializers.ChoiceField(
        choices=SupportTicket.Category.choices, default=SupportTicket.Category.OTHER
    )
    priority = serializers.ChoiceField(
        choices=SupportTicket.Priority.choices, default=SupportTicket.Priority.MEDIUM
    )
    subject = serializers.CharField(max_length=160)
    description = serializers.CharField()
    order_number = serializers.CharField(max_length=40, required=False, allow_blank=True)


class AdminSupportTicketUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=SupportTicket.Status.choices, required=False)
    priority = serializers.ChoiceField(choices=SupportTicket.Priority.choices, required=False)
    assigned_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Role.ADMIN),
        required=False,
        allow_null=True,
    )
    internal_notes = serializers.CharField(required=False, allow_blank=True)
    resolution_note = serializers.CharField(required=False, allow_blank=True)


class CommissionHistorySerializer(serializers.ModelSerializer):
    restaurant_name = serializers.CharField(source="restaurant.name", read_only=True)
    changed_by_username = serializers.CharField(
        source="changed_by.username", read_only=True, default="Admin"
    )

    class Meta:
        model = CommissionHistory
        fields = [
            "id",
            "restaurant",
            "restaurant_name",
            "previous_rate",
            "new_rate",
            "reason",
            "changed_by_username",
            "created_at",
        ]


class RestaurantSettlementSerializer(serializers.ModelSerializer):
    restaurant_name = serializers.CharField(source="restaurant.name", read_only=True)
    settled_by_username = serializers.CharField(
        source="settled_by.username", read_only=True, default=None
    )

    class Meta:
        model = RestaurantSettlement
        fields = [
            "id",
            "settlement_reference",
            "restaurant",
            "restaurant_name",
            "orders_count",
            "gross_sales",
            "commission_deducted",
            "net_payable",
            "status",
            "payout_notes",
            "settled_by_username",
            "settled_at",
            "created_at",
        ]
