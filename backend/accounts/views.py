from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db.models import Q
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import DeliveryPartnerProfile
from .permissions import IsAdminRole, IsDeliveryRole
from notifications.models import Notification
from notifications.services import notify_user
from .serializers import (
    AdminUserCreateSerializer,
    AdminUserUpdateSerializer,
    ChangePasswordSerializer,
    CustomTokenObtainPairSerializer,
    DeliveryPartnerProfileSerializer,
    DeliveryRegisterSerializer,
    LogoutSerializer,
    PartnerRegisterSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    UserProfileSerializer,
)


User = get_user_model()


class BasePublicRegisterView(generics.CreateAPIView):
    """Shared registration view issuing JWT tokens and enforcing auth throttling."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        notify_user(
            user,
            Notification.EventType.WELCOME,
            "Welcome to Zestora!",
            f"Hi {user.first_name or user.username}, your account is ready.",
        )

        refresh = CustomTokenObtainPairSerializer.get_token(user)

        return Response(
            {
                "user": UserProfileSerializer(user).data,
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
            status=status.HTTP_201_CREATED,
        )


class RegisterView(BasePublicRegisterView):
    """Register a new customer account."""

    serializer_class = RegisterSerializer


class PartnerRegisterView(BasePublicRegisterView):
    """Register a new Restaurant Partner account."""

    serializer_class = PartnerRegisterSerializer


class DeliveryRegisterView(BasePublicRegisterView):
    """Register a new Delivery Partner account (supports multipart KYC documents)."""

    serializer_class = DeliveryRegisterSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]


class CustomTokenObtainPairView(TokenObtainPairView):
    """Authenticate by username or email and return JWT tokens + user profile."""

    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class LogoutView(APIView):
    """Blacklist the provided refresh token to invalidate the user session."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            token.blacklist()
        except TokenError:
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {"detail": "Logged out successfully."},
            status=status.HTTP_200_OK,
        )


class UserProfileView(generics.RetrieveUpdateAPIView):
    """Retrieve or update the authenticated user's profile."""

    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class DeliveryPartnerProfileView(generics.RetrieveUpdateAPIView):
    """Allow authenticated Delivery Partners to view or update profile/KYC (requires verified to go online)."""

    serializer_class = DeliveryPartnerProfileSerializer
    permission_classes = [IsDeliveryRole]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        profile, _ = DeliveryPartnerProfile.objects.get_or_create(user=self.request.user)
        return profile


class ChangePasswordView(APIView):
    """Allow an authenticated user to change their password."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        return Response(
            {"detail": "Password updated successfully."},
            status=status.HTTP_200_OK,
        )


class PasswordResetRequestView(APIView):
    """Send a password reset link if an active account matches the given email."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email__iexact=email, is_active=True).first()

        if user is not None:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            frontend_url = getattr(settings, "FRONTEND_URL", "http://localhost:5173").rstrip("/")
            reset_link = f"{frontend_url}/reset-password?uid={uid}&token={token}"
            send_mail(
                subject="Reset your Zestora password",
                message=(
                    f"Hi {user.first_name or user.username},\n\n"
                    f"Use the link below to reset your password:\n{reset_link}\n\n"
                    "If you did not request this, you can safely ignore this email."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )

        return Response(
            {
                "detail": "If an active account exists with that email, a password reset link has been sent."
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    """Verify password reset uid + token and set a new password."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])

        return Response(
            {"detail": "Password has been reset successfully. You can now sign in."},
            status=status.HTTP_200_OK,
        )


class AdminUserListCreateView(generics.ListCreateAPIView):
    """Platform Admin endpoint to list/filter users and create accounts."""

    permission_classes = [IsAdminRole]

    def get_queryset(self):
        queryset = User.objects.select_related("delivery_profile").order_by("-date_joined")
        role = self.request.query_params.get("role")
        search = self.request.query_params.get("search")

        if role:
            queryset = queryset.filter(role=role.upper())
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search)
                | Q(email__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(phone__icontains=search)
            )
        return queryset

    def get_serializer_class(self):
        if self.request.method == "POST":
            return AdminUserCreateSerializer
        return AdminUserUpdateSerializer


class AdminUserDetailView(generics.RetrieveUpdateAPIView):
    """Platform Admin endpoint to inspect or update a user's role, status, or verification."""

    queryset = User.objects.select_related("delivery_profile").all()
    serializer_class = AdminUserUpdateSerializer
    permission_classes = [IsAdminRole]

    def perform_update(self, serializer):
        before_active = serializer.instance.is_active
        before_role = serializer.instance.role
        user = serializer.save()
        changes = []
        if before_active != user.is_active:
            changes.append(f"is_active: {before_active} -> {user.is_active}")
        if before_role != user.role:
            changes.append(f"role: {before_role} -> {user.role}")
        if changes:
            from platform_ops.services import log_admin_action

            log_admin_action(
                self.request.user,
                "USER_ACCOUNT_UPDATED",
                "User",
                user.id,
                f"Updated @{user.username} ({', '.join(changes)}). {user.suspension_reason}".strip(),
                metadata={"changes": changes, "reason": user.suspension_reason},
                request=self.request,
            )
