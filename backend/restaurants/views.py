from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import (
    IsAdminRole,
    IsRestaurantOwner,
    IsRestaurantPartnerRole,
)
from config.pagination import StandardResultsSetPagination
from .models import Restaurant
from .serializers import (
    RestaurantAdminSerializer,
    RestaurantPartnerSerializer,
    RestaurantPublicSerializer,
)


class RestaurantListView(generics.ListAPIView):
    """Public list of active, approved restaurants with search, location, cuisine, and sorting."""

    serializer_class = RestaurantPublicSerializer
    permission_classes = [AllowAny]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        queryset = Restaurant.objects.filter(
            is_active=True,
            approval_status=Restaurant.ApprovalStatus.APPROVED,
        )
        params = self.request.query_params

        search = (params.get("search") or "").strip()
        city = (params.get("city") or "").strip()
        area = (params.get("area") or "").strip()
        cuisine = (params.get("cuisine") or "").strip()
        is_open = params.get("is_open")
        is_featured = params.get("is_featured")
        min_rating = params.get("min_rating")
        max_delivery_time = params.get("max_delivery_time")
        max_cost_for_two = params.get("max_cost_for_two")
        ordering = params.get("ordering")

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(cuisine_types__icontains=search)
                | Q(area__icontains=search)
                | Q(city__icontains=search)
                | Q(tagline__icontains=search)
            )
        if city:
            queryset = queryset.filter(city__iexact=city)
        if area:
            queryset = queryset.filter(area__icontains=area)
        if cuisine:
            queryset = queryset.filter(cuisine_types__icontains=cuisine)
        if is_open in ("true", "1", "True"):
            queryset = queryset.filter(is_open=True)
        if is_featured in ("true", "1", "True"):
            queryset = queryset.filter(is_featured=True)

        if min_rating:
            try:
                queryset = queryset.filter(rating__gte=float(min_rating))
            except ValueError:
                pass

        if max_delivery_time:
            try:
                queryset = queryset.filter(estimated_delivery_minutes__lte=int(max_delivery_time))
            except ValueError:
                pass

        if max_cost_for_two:
            try:
                queryset = queryset.filter(average_cost_for_two__lte=int(max_cost_for_two))
            except ValueError:
                pass

        ordering_map = {
            "rating": ("-rating", "-total_ratings", "name"),
            "delivery_time": ("estimated_delivery_minutes", "-rating", "name"),
            "cost_low": ("average_cost_for_two", "-rating", "name"),
            "cost_high": ("-average_cost_for_two", "-rating", "name"),
            "newest": ("-created_at",),
        }
        order_fields = ordering_map.get(ordering)
        if order_fields:
            queryset = queryset.order_by(*order_fields)

        return queryset


class RestaurantDetailView(generics.RetrieveAPIView):
    """Public detail endpoint for a single active, approved restaurant by slug."""

    queryset = Restaurant.objects.filter(
        is_active=True,
        approval_status=Restaurant.ApprovalStatus.APPROVED,
    )
    serializer_class = RestaurantPublicSerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"


class RestaurantLocationsView(APIView):
    """Returns active service cities, areas, and cuisines derived from approved restaurant rows."""

    permission_classes = [AllowAny]

    def get(self, request):
        active_restaurants = Restaurant.objects.filter(
            is_active=True,
            approval_status=Restaurant.ApprovalStatus.APPROVED,
        )
        cities = sorted(
            {
                city.strip()
                for city in active_restaurants.values_list("city", flat=True)
                if city and city.strip()
            }
        )

        area_pairs = (
            active_restaurants.values("area", "city")
            .distinct()
            .order_by("city", "area")
        )
        areas = [
            {"area": row["area"], "city": row["city"]}
            for row in area_pairs
            if row["area"] and row["city"]
        ]

        cuisines_set = set()
        for raw_cuisines in active_restaurants.values_list("cuisine_types", flat=True):
            for item in raw_cuisines.split(","):
                cleaned = item.strip()
                if cleaned:
                    cuisines_set.add(cleaned)

        return Response(
            {
                "cities": cities,
                "areas": areas,
                "cuisines": sorted(cuisines_set),
            }
        )


class PartnerAssignedRestaurantView(APIView):
    """Retrieve, register (first time), or update the logged-in partner's assigned restaurant."""

    permission_classes = [IsRestaurantPartnerRole]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def _get_assigned_restaurant(self, user):
        return Restaurant.objects.filter(owner=user).order_by("-created_at").first()

    def get(self, request):
        restaurant = self._get_assigned_restaurant(request.user)
        if restaurant is None:
            return Response(
                {"detail": "No restaurant is assigned to your account yet."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            RestaurantPartnerSerializer(restaurant, context={"request": request}).data
        )

    def post(self, request):
        if self._get_assigned_restaurant(request.user) is not None:
            return Response(
                {"detail": "Your account already has an assigned restaurant."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = RestaurantPartnerSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        restaurant = serializer.save(
            owner=request.user,
            approval_status=Restaurant.ApprovalStatus.PENDING,
        )
        return Response(
            RestaurantPartnerSerializer(restaurant, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    def patch(self, request):
        restaurant = self._get_assigned_restaurant(request.user)
        if restaurant is None:
            return Response(
                {"detail": "No restaurant is assigned to your account yet."},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = RestaurantPartnerSerializer(
            restaurant,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response(
            RestaurantPartnerSerializer(updated, context={"request": request}).data
        )


class PartnerRestaurantListCreateView(generics.ListCreateAPIView):
    """Restaurant Partner endpoint returning only the partner's assigned restaurant(s)."""

    serializer_class = RestaurantPartnerSerializer
    permission_classes = [IsRestaurantPartnerRole]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        return Restaurant.objects.filter(owner=self.request.user).order_by("-created_at")

    def perform_create(self, serializer):
        if Restaurant.objects.filter(owner=self.request.user).exists():
            raise ValidationError(
                {"detail": "Your account already has an assigned restaurant."}
            )
        serializer.save(
            owner=self.request.user,
            approval_status=Restaurant.ApprovalStatus.PENDING,
        )


class PartnerRestaurantDetailView(generics.RetrieveUpdateAPIView):
    """Restaurant Partner endpoint to update only their own assigned restaurant."""

    queryset = Restaurant.objects.all()
    serializer_class = RestaurantPartnerSerializer
    permission_classes = [IsRestaurantPartnerRole, IsRestaurantOwner]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        obj = get_object_or_404(Restaurant, pk=self.kwargs["pk"])
        self.check_object_permissions(self.request, obj)
        return obj


class AdminRestaurantListCreateView(generics.ListCreateAPIView):
    """Platform Admin endpoint to list all restaurants and create new ones."""

    serializer_class = RestaurantAdminSerializer
    permission_classes = [IsAdminRole]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        queryset = Restaurant.objects.select_related("owner").order_by("-created_at")
        search = (self.request.query_params.get("search") or "").strip()
        approval = (self.request.query_params.get("approval_status") or "").strip()
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(city__icontains=search)
                | Q(area__icontains=search)
                | Q(cuisine_types__icontains=search)
            )
        if approval:
            queryset = queryset.filter(approval_status=approval.upper())
        return queryset

    def perform_create(self, serializer):
        owner = serializer.validated_data.get("owner") or self.request.user
        serializer.save(owner=owner)


class AdminRestaurantDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Platform Admin endpoint to view, edit, approve/suspend, set commission, or remove."""

    queryset = Restaurant.objects.select_related("owner").all()
    serializer_class = RestaurantAdminSerializer
    permission_classes = [IsAdminRole]
    parser_classes = [MultiPartParser, FormParser, JSONParser]


class AdminRestaurantApprovalActionView(APIView):
    """Platform Admin moderation endpoint: Approve, Reject, Request Docs, Suspend, or Reactivate."""

    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        restaurant = get_object_or_404(Restaurant.objects.select_related("owner"), pk=pk)
        action = str(request.data.get("action") or "").strip().upper()
        reason = str(request.data.get("reason") or request.data.get("notes") or "").strip()

        valid_actions = {"APPROVED", "REJECTED", "DOCS_REQUESTED", "SUSPENDED", "REACTIVATE"}
        if action not in valid_actions:
            return Response(
                {"detail": f"Unsupported moderation action '{action}'."},
                status=400,
            )

        if action in {"REJECTED", "DOCS_REQUESTED"} and not reason:
            return Response(
                {"detail": "Please provide notes explaining the rejection or document request."},
                status=400,
            )

        if action == "APPROVED" or action == "REACTIVATE":
            restaurant.approval_status = Restaurant.ApprovalStatus.APPROVED
            restaurant.is_active = True
            restaurant.verification_notes = reason or restaurant.verification_notes
            restaurant.rejection_reason = ""
        elif action == "REJECTED":
            restaurant.approval_status = Restaurant.ApprovalStatus.REJECTED
            restaurant.is_active = False
            restaurant.rejection_reason = reason
            restaurant.verification_notes = reason
        elif action == "DOCS_REQUESTED":
            restaurant.approval_status = Restaurant.ApprovalStatus.DOCS_REQUESTED
            restaurant.verification_notes = reason
        elif action == "SUSPENDED":
            restaurant.approval_status = Restaurant.ApprovalStatus.SUSPENDED
            restaurant.is_active = False
            restaurant.verification_notes = reason or "Suspended by Platform Admin."

        restaurant.save()

        if restaurant.owner:
            from notifications.models import Notification
            from notifications.services import notify_user

            notify_user(
                restaurant.owner,
                Notification.EventType.RESTAURANT_STATUS,
                f"Restaurant status: {restaurant.get_approval_status_display()}",
                reason or f"{restaurant.name} is now {restaurant.get_approval_status_display()}.",
            )

        from platform_ops.services import log_admin_action

        log_admin_action(
            request.user,
            f"RESTAURANT_{action}",
            "Restaurant",
            restaurant.id,
            f"Set {restaurant.name} status to {restaurant.approval_status}. {reason}".strip(),
            metadata={"approval_status": restaurant.approval_status, "reason": reason},
            request=request,
        )

        return Response(
            RestaurantAdminSerializer(restaurant, context={"request": request}).data
        )
