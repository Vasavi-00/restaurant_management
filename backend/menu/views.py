from django.db.models import Count, Q
from rest_framework import generics
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny

from accounts.permissions import IsAdminRole
from restaurants.models import Restaurant
from .models import Category
from .serializers import CategoryAdminSerializer, CategoryPublicSerializer


class CategoryListView(generics.ListAPIView):
    """Public list of active food categories with counts of available dishes."""

    serializer_class = CategoryPublicSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return (
            Category.objects.filter(is_active=True)
            .annotate(
                product_count=Count(
                    "products",
                    filter=Q(
                        products__is_available=True,
                        products__restaurant__is_active=True,
                        products__restaurant__approval_status=Restaurant.ApprovalStatus.APPROVED,
                    ),
                )
            )
            .order_by("display_order", "name")
        )


class AdminCategoryListCreateView(generics.ListCreateAPIView):
    """Platform Admin endpoint to list all categories and create new ones."""

    queryset = Category.objects.all().order_by("display_order", "name")
    serializer_class = CategoryAdminSerializer
    permission_classes = [IsAdminRole]
    parser_classes = [MultiPartParser, FormParser, JSONParser]


class AdminCategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Platform Admin endpoint to view, edit, or delete a food category."""

    queryset = Category.objects.all()
    serializer_class = CategoryAdminSerializer
    permission_classes = [IsAdminRole]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
