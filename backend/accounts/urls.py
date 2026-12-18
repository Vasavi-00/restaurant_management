from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    AdminUserDetailView,
    AdminUserListCreateView,
    ChangePasswordView,
    CustomTokenObtainPairView,
    DeliveryPartnerProfileView,
    DeliveryRegisterView,
    LogoutView,
    PartnerRegisterView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    RegisterView,
    UserProfileView,
)


urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("register/partner/", PartnerRegisterView.as_view(), name="register_partner"),
    path("register/delivery/", DeliveryRegisterView.as_view(), name="register_delivery"),
    path("login/", CustomTokenObtainPairView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("profile/", UserProfileView.as_view(), name="profile"),
    path(
        "delivery/profile/",
        DeliveryPartnerProfileView.as_view(),
        name="delivery_profile",
    ),
    path("change-password/", ChangePasswordView.as_view(), name="change_password"),
    path("password-reset/", PasswordResetRequestView.as_view(), name="password_reset"),
    path(
        "password-reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path("users/", AdminUserListCreateView.as_view(), name="admin_user_list_create"),
    path("users/<int:pk>/", AdminUserDetailView.as_view(), name="admin_user_detail"),
]
