from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.db.models import F, Q
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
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
from restaurants.models import Restaurant
from .ai_menu_agent import attach_generated_image, generate_menu_from_prompt
from .models import Product
from .serializers import (
    AIMenuCommitSerializer,
    AIMenuPromptSerializer,
    PartnerProductSerializer,
    ProductPublicSerializer,
    ProductWriteSerializer,
)


class ProductListView(generics.ListAPIView):
    """Public product listing with search, category, restaurant, price, and dietary filters."""

    serializer_class = ProductPublicSerializer
    permission_classes = [AllowAny]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        queryset = (
            Product.objects.select_related("restaurant", "category")
            .filter(
                is_available=True,
                restaurant__is_active=True,
                restaurant__approval_status=Restaurant.ApprovalStatus.APPROVED,
            )
            .annotate(effective_sort_price=Coalesce("discounted_price", "price"))
        )
        params = self.request.query_params

        search = (params.get("search") or "").strip()
        restaurant = (params.get("restaurant") or "").strip()
        category = (params.get("category") or "").strip()
        city = (params.get("city") or "").strip()
        dietary_type = (params.get("dietary_type") or "").strip()
        is_available = params.get("is_available")
        is_bestseller = params.get("is_bestseller")
        is_featured = params.get("is_featured")
        min_price = params.get("min_price")
        max_price = params.get("max_price")
        ordering = params.get("ordering")

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(description__icontains=search)
                | Q(ingredients__icontains=search)
                | Q(category__name__icontains=search)
                | Q(restaurant__name__icontains=search)
            )
        if restaurant:
            if restaurant.isdigit():
                queryset = queryset.filter(restaurant_id=int(restaurant))
            else:
                queryset = queryset.filter(restaurant__slug=restaurant)
        if category:
            if category.isdigit():
                queryset = queryset.filter(category_id=int(category))
            else:
                queryset = queryset.filter(category__slug=category)
        if city:
            queryset = queryset.filter(restaurant__city__iexact=city)
        if dietary_type:
            queryset = queryset.filter(dietary_type=dietary_type.upper())
        if is_available in ("true", "1", "True"):
            queryset = queryset.filter(is_available=True)
        if is_bestseller in ("true", "1", "True"):
            queryset = queryset.filter(is_bestseller=True)
        if is_featured in ("true", "1", "True"):
            queryset = queryset.filter(is_featured=True)

        if min_price:
            try:
                queryset = queryset.filter(
                    effective_sort_price__gte=Decimal(min_price)
                )
            except (InvalidOperation, ValueError):
                pass
        if max_price:
            try:
                queryset = queryset.filter(
                    effective_sort_price__lte=Decimal(max_price)
                )
            except (InvalidOperation, ValueError):
                pass

        ordering_map = {
            "price_low": ("effective_sort_price", "name"),
            "price_high": ("-effective_sort_price", "name"),
            "bestseller": ("-is_bestseller", "-is_featured", "name"),
            "newest": ("-created_at",),
        }
        order_fields = ordering_map.get(ordering)
        if order_fields:
            queryset = queryset.order_by(*order_fields)
        else:
            queryset = queryset.order_by("-is_bestseller", "-is_featured", F("name").asc())

        return queryset


class ProductDetailView(generics.RetrieveAPIView):
    """Public detail endpoint for an available dish from an active approved restaurant."""

    queryset = Product.objects.select_related("restaurant", "category").filter(
        is_available=True,
        restaurant__is_active=True,
        restaurant__approval_status=Restaurant.ApprovalStatus.APPROVED,
    )
    serializer_class = ProductPublicSerializer
    permission_classes = [AllowAny]


class PartnerProductListCreateView(generics.ListCreateAPIView):
    """Restaurant Partner endpoint scoped strictly to the logged-in partner's restaurant."""

    serializer_class = PartnerProductSerializer
    permission_classes = [IsRestaurantPartnerRole]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        queryset = Product.objects.select_related("restaurant", "category").filter(
            restaurant__owner=self.request.user
        )
        restaurant_id = self.request.query_params.get("restaurant")
        if restaurant_id and restaurant_id.isdigit():
            target_id = int(restaurant_id)
            if not Restaurant.objects.filter(pk=target_id, owner=self.request.user).exists():
                raise PermissionDenied(
                    "You do not have permission to view another restaurant's menu."
                )
            queryset = queryset.filter(restaurant_id=target_id)
        return queryset.order_by("-created_at")


class PartnerProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Restaurant Partner endpoint enforcing object-level ownership on every dish."""

    queryset = Product.objects.select_related("restaurant", "category").all()
    serializer_class = PartnerProductSerializer
    permission_classes = [IsRestaurantPartnerRole, IsRestaurantOwner]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        obj = get_object_or_404(
            Product.objects.select_related("restaurant", "category"),
            pk=self.kwargs["pk"],
        )
        self.check_object_permissions(self.request, obj)
        return obj


class PartnerAIMenuAgentView(APIView):
    """Generate structured dishes for the logged-in partner's restaurant from a natural-language prompt."""

    permission_classes = [IsRestaurantPartnerRole]

    def post(self, request):
        restaurant = (
            Restaurant.objects.filter(owner=request.user).order_by("-created_at").first()
        )
        if restaurant is None:
            return Response(
                {
                    "detail": (
                        "No restaurant is assigned to your account. Register your restaurant before using the AI Menu Agent."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AIMenuPromptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = generate_menu_from_prompt(
            serializer.validated_data["prompt"],
            restaurant,
        )

        if serializer.validated_data["auto_save"] and result["dishes"]:
            commit_ser = AIMenuCommitSerializer(
                data={
                    "dishes": result["dishes"],
                    "generate_images": serializer.validated_data["generate_images"],
                }
            )
            commit_ser.is_valid(raise_exception=True)
            created_products = _save_ai_dishes_for_restaurant(
                restaurant,
                commit_ser.validated_data["dishes"],
                commit_ser.validated_data["generate_images"],
            )
            return Response(
                {
                    "engine": result["engine"],
                    "summary": result["summary"],
                    "saved_count": len(created_products),
                    "created_products": PartnerProductSerializer(
                        created_products,
                        many=True,
                        context={"request": request},
                    ).data,
                    "dishes": result["dishes"],
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(result, status=status.HTTP_200_OK)


class PartnerAIMenuCommitView(APIView):
    """Save reviewed AI-generated dishes into the logged-in partner's assigned restaurant."""

    permission_classes = [IsRestaurantPartnerRole]

    def post(self, request):
        restaurant = (
            Restaurant.objects.filter(owner=request.user).order_by("-created_at").first()
        )
        if restaurant is None:
            return Response(
                {"detail": "No restaurant is assigned to your account."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AIMenuCommitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        created_products = _save_ai_dishes_for_restaurant(
            restaurant,
            serializer.validated_data["dishes"],
            serializer.validated_data["generate_images"],
        )

        return Response(
            {
                "saved_count": len(created_products),
                "created_products": PartnerProductSerializer(
                    created_products,
                    many=True,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


def _save_ai_dishes_for_restaurant(
    restaurant: Restaurant,
    dishes: list[dict],
    generate_images: bool,
) -> list[Product]:
    created_items = []
    with transaction.atomic():
        for dish in dishes:
            product = Product.objects.create(
                restaurant=restaurant,
                category=dish.get("category"),
                name=dish["name"].strip(),
                description=dish.get("description", ""),
                ingredients=dish.get("ingredients", ""),
                price=dish["price"],
                discounted_price=dish.get("discounted_price"),
                dietary_type=dish.get("dietary_type", Product.DietaryType.VEG),
                preparation_time_minutes=dish.get("preparation_time_minutes", 20),
                is_bestseller=dish.get("is_bestseller", False),
                is_available=dish.get("is_available", True),
            )
            if generate_images:
                attach_generated_image(product)
            created_items.append(product)
    return created_items


class AdminProductListCreateView(generics.ListCreateAPIView):
    """Platform Admin endpoint to list, filter, and create products for any restaurant."""

    serializer_class = ProductWriteSerializer
    permission_classes = [IsAdminRole]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        queryset = Product.objects.select_related("restaurant", "category").order_by(
            "-created_at"
        )
        restaurant_id = self.request.query_params.get("restaurant")
        search = (self.request.query_params.get("search") or "").strip()
        if restaurant_id and restaurant_id.isdigit():
            queryset = queryset.filter(restaurant_id=int(restaurant_id))
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(restaurant__name__icontains=search)
            )
        return queryset


class AdminProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Platform Admin endpoint to inspect, update, or delete any product."""

    queryset = Product.objects.select_related("restaurant", "category").all()
    serializer_class = ProductWriteSerializer
    permission_classes = [IsAdminRole]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
