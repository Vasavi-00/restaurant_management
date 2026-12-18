from django.db import models
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework import serializers
from django.utils import timezone

from accounts.permissions import IsAdminRole
from .models import Coupon


class CouponSerializer(serializers.ModelSerializer):
    """Serializer for coupons and promotional offers."""

    restaurant_name = serializers.CharField(
        source="restaurant.name", read_only=True, default=None
    )

    class Meta:
        model = Coupon
        fields = [
            "id",
            "code",
            "title",
            "description",
            "restaurant",
            "restaurant_name",
            "discount_type",
            "discount_value",
            "max_discount_amount",
            "min_order_amount",
            "valid_from",
            "valid_until",
            "usage_limit",
            "used_count",
            "is_active",
        ]
        read_only_fields = ["id", "used_count", "restaurant_name"]


class CouponPublicListView(generics.ListAPIView):
    """Public list of active, currently valid offers & coupon codes."""

    serializer_class = CouponSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        now = timezone.now()
        queryset = (
            Coupon.objects.select_related("restaurant")
            .filter(is_active=True, valid_from__lte=now)
            .filter(models.Q(valid_until__isnull=True) | models.Q(valid_until__gte=now))
        )
        restaurant_id = self.request.query_params.get("restaurant")
        if restaurant_id and restaurant_id.isdigit():
            queryset = queryset.filter(
                models.Q(restaurant__isnull=True) | models.Q(restaurant_id=int(restaurant_id))
            )
        return queryset


class AdminCouponListCreateView(generics.ListCreateAPIView):
    """Platform Admin endpoint to view and create coupons."""

    queryset = Coupon.objects.select_related("restaurant").all()
    serializer_class = CouponSerializer
    permission_classes = [IsAdminRole]


class AdminCouponDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Platform Admin endpoint to edit or delete a coupon."""

    queryset = Coupon.objects.all()
    serializer_class = CouponSerializer
    permission_classes = [IsAdminRole]
