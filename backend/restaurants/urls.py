from django.urls import path

from .views import (
    AdminRestaurantApprovalActionView,
    AdminRestaurantDetailView,
    AdminRestaurantListCreateView,
    PartnerAssignedRestaurantView,
    PartnerRestaurantDetailView,
    PartnerRestaurantListCreateView,
    RestaurantDetailView,
    RestaurantListView,
    RestaurantLocationsView,
)


urlpatterns = [
    path("", RestaurantListView.as_view(), name="restaurant_list"),
    path("locations/", RestaurantLocationsView.as_view(), name="restaurant_locations"),
    path(
        "partner/my-restaurant/",
        PartnerAssignedRestaurantView.as_view(),
        name="partner_assigned_restaurant",
    ),
    path(
        "partner/my-restaurants/",
        PartnerRestaurantListCreateView.as_view(),
        name="partner_restaurant_list_create",
    ),
    path(
        "partner/my-restaurants/<int:pk>/",
        PartnerRestaurantDetailView.as_view(),
        name="partner_restaurant_detail",
    ),
    path(
        "admin/manage/",
        AdminRestaurantListCreateView.as_view(),
        name="admin_restaurant_list_create",
    ),
    path(
        "admin/manage/<int:pk>/",
        AdminRestaurantDetailView.as_view(),
        name="admin_restaurant_detail",
    ),
    path(
        "admin/manage/<int:pk>/review/",
        AdminRestaurantApprovalActionView.as_view(),
        name="admin_restaurant_review",
    ),
    path("<slug:slug>/", RestaurantDetailView.as_view(), name="restaurant_detail"),
]
