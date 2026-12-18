from django.urls import path

from .views import (
    AdminProductDetailView,
    AdminProductListCreateView,
    PartnerAIMenuAgentView,
    PartnerAIMenuCommitView,
    PartnerProductDetailView,
    PartnerProductListCreateView,
    ProductDetailView,
    ProductListView,
)


urlpatterns = [
    path("", ProductListView.as_view(), name="product_list"),
    path(
        "partner/my-products/",
        PartnerProductListCreateView.as_view(),
        name="partner_product_list_create",
    ),
    path(
        "partner/my-products/<int:pk>/",
        PartnerProductDetailView.as_view(),
        name="partner_product_detail",
    ),
    path(
        "partner/ai-menu-agent/",
        PartnerAIMenuAgentView.as_view(),
        name="partner_ai_menu_agent",
    ),
    path(
        "partner/ai-menu-agent/commit/",
        PartnerAIMenuCommitView.as_view(),
        name="partner_ai_menu_commit",
    ),
    path(
        "admin/manage/",
        AdminProductListCreateView.as_view(),
        name="admin_product_list_create",
    ),
    path(
        "admin/manage/<int:pk>/",
        AdminProductDetailView.as_view(),
        name="admin_product_detail",
    ),
    path("<int:pk>/", ProductDetailView.as_view(), name="product_detail"),
]
