from django.urls import path

from .views import (
    AdminReviewListView,
    AdminReviewModerateView,
    CustomerReviewCreateListView,
    FavoriteProductsView,
    FavoriteRestaurantsView,
    RestaurantReviewListView,
    ReviewReportView,
)


urlpatterns = [
    path("", CustomerReviewCreateListView.as_view(), name="customer_reviews"),
    path(
        "restaurant/<slug:slug>/",
        RestaurantReviewListView.as_view(),
        name="restaurant_reviews",
    ),
    path("<int:pk>/report/", ReviewReportView.as_view(), name="review_report"),
    path("admin/all/", AdminReviewListView.as_view(), name="admin_review_list"),
    path(
        "admin/<int:pk>/moderate/",
        AdminReviewModerateView.as_view(),
        name="admin_review_moderate",
    ),
    path(
        "favorites/restaurants/",
        FavoriteRestaurantsView.as_view(),
        name="favorite_restaurants",
    ),
    path(
        "favorites/products/",
        FavoriteProductsView.as_view(),
        name="favorite_products",
    ),
]
