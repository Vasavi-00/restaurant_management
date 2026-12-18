from django.urls import path

from .views import (
    AdminCategoryDetailView,
    AdminCategoryListCreateView,
    CategoryListView,
)


urlpatterns = [
    path("categories/", CategoryListView.as_view(), name="category_list"),
    path(
        "admin/categories/",
        AdminCategoryListCreateView.as_view(),
        name="admin_category_list_create",
    ),
    path(
        "admin/categories/<int:pk>/",
        AdminCategoryDetailView.as_view(),
        name="admin_category_detail",
    ),
]
