from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole, IsCustomerRole
from orders.models import Order
from products.models import Product
from products.serializers import ProductPublicSerializer
from restaurants.models import Restaurant
from restaurants.serializers import RestaurantPublicSerializer
from .models import FavoriteProduct, FavoriteRestaurant, Review


class ReviewSerializer(serializers.ModelSerializer):
    """Serializer for verified restaurant reviews tied to completed orders."""

    customer_name = serializers.SerializerMethodField()
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    restaurant_name = serializers.CharField(source="restaurant.name", read_only=True)

    class Meta:
        model = Review
        fields = [
            "id",
            "order",
            "order_number",
            "restaurant",
            "restaurant_name",
            "customer_name",
            "rating",
            "comment",
            "is_reported",
            "report_reason",
            "is_hidden",
            "moderation_reason",
            "moderated_at",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "order_number",
            "restaurant",
            "restaurant_name",
            "customer_name",
            "is_reported",
            "report_reason",
            "is_hidden",
            "moderation_reason",
            "moderated_at",
            "created_at",
        ]

    def get_customer_name(self, obj):
        full = f"{obj.customer.first_name} {obj.customer.last_name}".strip()
        return full or obj.customer.username


class CreateReviewSerializer(serializers.Serializer):
    """Input serializer enforcing delivered-order eligibility and preventing duplicates."""

    order_number = serializers.CharField(max_length=40)
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(required=False, allow_blank=True, max_length=1000, default="")


class RestaurantReviewListView(generics.ListAPIView):
    """Public list of genuine customer reviews for a restaurant."""

    serializer_class = ReviewSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Review.objects.select_related("customer", "order", "restaurant").filter(
            restaurant__slug=self.kwargs["slug"],
            is_hidden=False,
        )


class CustomerReviewCreateListView(APIView):
    """List customer's own reviews or submit a new review for a delivered order."""

    permission_classes = [IsCustomerRole]

    def get(self, request):
        reviews = Review.objects.select_related(
            "customer", "order", "restaurant"
        ).filter(customer=request.user)
        return Response(ReviewSerializer(reviews, many=True).data)

    def post(self, request):
        serializer = CreateReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        order = get_object_or_404(
            Order.objects.select_related("restaurant"),
            order_number=data["order_number"],
            customer=request.user,
        )

        if order.status != Order.Status.DELIVERED:
            return Response(
                {"detail": "You can only rate and review completed (delivered) orders."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if Review.objects.filter(order=order).exists():
            return Response(
                {"detail": "You have already reviewed this order."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            review = Review.objects.create(
                order=order,
                customer=request.user,
                restaurant=order.restaurant,
                rating=data["rating"],
                comment=data.get("comment", "").strip(),
            )
            from platform_ops.services import recalculate_restaurant_rating

            recalculate_restaurant_rating(order.restaurant)

        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)


class ReviewReportView(APIView):
    """Allow an authenticated user (e.g. restaurant partner or customer) to report an abusive review."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        review = get_object_or_404(Review, pk=pk)
        reason = str(request.data.get("reason") or "").strip()
        if not reason:
            return Response(
                {"detail": "Please provide a reason for reporting this review."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        review.is_reported = True
        review.report_reason = reason
        review.save(update_fields=["is_reported", "report_reason", "updated_at"])
        return Response(ReviewSerializer(review).data)


class AdminReviewListView(generics.ListAPIView):
    """Admin review moderation queue with filter support."""

    serializer_class = ReviewSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        qs = Review.objects.select_related("customer", "order", "restaurant").all()
        if self.request.query_params.get("reported_only") == "true":
            qs = qs.filter(is_reported=True)
        if self.request.query_params.get("hidden_only") == "true":
            qs = qs.filter(is_hidden=True)
        restaurant_id = (self.request.query_params.get("restaurant") or "").strip()
        if restaurant_id and restaurant_id.isdigit():
            qs = qs.filter(restaurant_id=int(restaurant_id))
        return qs


class AdminReviewModerateView(APIView):
    """Hide or restore a customer review with mandatory moderation reason & rating recalculation."""

    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        review = get_object_or_404(Review.objects.select_related("restaurant"), pk=pk)
        hide = request.data.get("is_hidden")
        reason = str(request.data.get("moderation_reason") or "").strip()
        if hide is None:
            return Response(
                {"detail": "Provide boolean 'is_hidden'."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if bool(hide) and not reason:
            return Response(
                {"detail": "Provide a moderation_reason when hiding a review."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            review.is_hidden = bool(hide)
            review.moderation_reason = reason
            review.moderated_by = request.user
            review.moderated_at = timezone.now()
            if not review.is_hidden:
                review.is_reported = False
            review.save()
            from platform_ops.services import log_admin_action, recalculate_restaurant_rating

            recalculate_restaurant_rating(review.restaurant)
            log_admin_action(
                request.user,
                "REVIEW_HIDDEN" if review.is_hidden else "REVIEW_RESTORED",
                "Review",
                review.id,
                f"{'Hid' if review.is_hidden else 'Restored'} review #{review.id} for {review.restaurant.name}. Reason: {reason}",
                metadata={"is_hidden": review.is_hidden, "reason": reason},
                request=request,
            )

        return Response(ReviewSerializer(review).data)


class FavoriteRestaurantsView(APIView):
    """List or toggle customer's favorite restaurants."""

    permission_classes = [IsCustomerRole]

    def get(self, request):
        favs = FavoriteRestaurant.objects.select_related("restaurant").filter(
            user=request.user,
            restaurant__is_active=True,
            restaurant__approval_status=Restaurant.ApprovalStatus.APPROVED,
        )
        restaurants = [f.restaurant for f in favs]
        return Response(
            RestaurantPublicSerializer(
                restaurants, many=True, context={"request": request}
            ).data
        )

    def post(self, request):
        restaurant_id = request.data.get("restaurant_id")
        restaurant = get_object_or_404(
            Restaurant,
            pk=restaurant_id,
            is_active=True,
            approval_status=Restaurant.ApprovalStatus.APPROVED,
        )
        existing = FavoriteRestaurant.objects.filter(
            user=request.user, restaurant=restaurant
        ).first()
        if existing is not None:
            existing.delete()
            return Response({"favorited": False, "restaurant_id": restaurant.id})

        FavoriteRestaurant.objects.create(user=request.user, restaurant=restaurant)
        return Response(
            {"favorited": True, "restaurant_id": restaurant.id},
            status=status.HTTP_201_CREATED,
        )


class FavoriteProductsView(APIView):
    """List or toggle customer's favorite dishes."""

    permission_classes = [IsCustomerRole]

    def get(self, request):
        favs = FavoriteProduct.objects.select_related(
            "product", "product__restaurant", "product__category"
        ).filter(
            user=request.user,
            product__restaurant__is_active=True,
            product__restaurant__approval_status=Restaurant.ApprovalStatus.APPROVED,
        )
        products = [f.product for f in favs]
        return Response(
            ProductPublicSerializer(
                products, many=True, context={"request": request}
            ).data
        )

    def post(self, request):
        product_id = request.data.get("product_id")
        product = get_object_or_404(
            Product.objects.select_related("restaurant"),
            pk=product_id,
            restaurant__is_active=True,
            restaurant__approval_status=Restaurant.ApprovalStatus.APPROVED,
        )
        existing = FavoriteProduct.objects.filter(
            user=request.user, product=product
        ).first()
        if existing is not None:
            existing.delete()
            return Response({"favorited": False, "product_id": product.id})

        FavoriteProduct.objects.create(user=request.user, product=product)
        return Response(
            {"favorited": True, "product_id": product.id},
            status=status.HTTP_201_CREATED,
        )
