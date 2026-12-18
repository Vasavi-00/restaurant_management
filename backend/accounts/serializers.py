from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.db import transaction
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode

from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import DeliveryPartnerProfile
from config.validators import validate_uploaded_document, validate_uploaded_image


User = get_user_model()


def _validate_unique_email(email, instance=None):
    normalized = (email or "").strip().lower()
    if not normalized:
        raise serializers.ValidationError("Email address is required.")
    qs = User.objects.filter(email__iexact=normalized)
    if instance is not None:
        qs = qs.exclude(pk=instance.pk)
    if qs.exists():
        raise serializers.ValidationError("An account with this email already exists.")
    return normalized


class DeliveryPartnerProfileSerializer(serializers.ModelSerializer):
    """Serializer for delivery partner verification, vehicle, bank, and online state."""

    class Meta:
        model = DeliveryPartnerProfile
        fields = [
            "id",
            "profile_photo",
            "date_of_birth",
            "residential_address",
            "city",
            "vehicle_type",
            "vehicle_number",
            "license_number",
            "license_document",
            "id_document_type",
            "id_document_number",
            "id_document",
            "bank_account_holder",
            "bank_account_number",
            "bank_ifsc_code",
            "bank_name",
            "is_online",
            "is_verified",
            "verification_status",
            "verification_notes",
            "last_latitude",
            "last_longitude",
            "last_location_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "is_verified",
            "verification_status",
            "verification_notes",
            "last_latitude",
            "last_longitude",
            "last_location_at",
            "updated_at",
        ]


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for reading and updating the authenticated user's profile."""

    delivery_profile = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "phone",
            "role",
            "admin_level",
            "is_active",
            "is_superuser",
            "date_joined",
            "delivery_profile",
        ]
        read_only_fields = [
            "id",
            "username",
            "role",
            "admin_level",
            "is_active",
            "is_superuser",
            "date_joined",
            "delivery_profile",
        ]

    def get_delivery_profile(self, obj):
        if obj.role != User.Role.DELIVERY:
            return None
        profile, _ = DeliveryPartnerProfile.objects.get_or_create(user=obj)
        return DeliveryPartnerProfileSerializer(profile).data

    def validate_email(self, value):
        return _validate_unique_email(value, instance=self.instance)


class RegisterSerializer(serializers.ModelSerializer):
    """Public customer registration serializer."""

    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password],
    )
    confirm_password = serializers.CharField(
        write_only=True,
        required=False,
    )

    default_role = User.Role.CUSTOMER

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "phone",
            "password",
            "confirm_password",
            "role",
        ]
        read_only_fields = ["id", "role"]

    def validate_email(self, value):
        return _validate_unique_email(value)

    def validate(self, attrs):
        confirm_password = attrs.pop("confirm_password", None)
        if confirm_password is not None and attrs["password"] != confirm_password:
            raise serializers.ValidationError(
                {"confirm_password": "Passwords do not match."}
            )
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
            phone=validated_data.get("phone", ""),
            role=self.default_role,
        )


class PartnerRegisterSerializer(RegisterSerializer):
    """Public self-registration for Restaurant Partners."""

    default_role = User.Role.RESTAURANT


class DeliveryRegisterSerializer(RegisterSerializer):
    """Public self-registration for Delivery Partners with KYC, vehicle, and bank details."""

    default_role = User.Role.DELIVERY
    profile_photo = serializers.ImageField(write_only=True, required=False, allow_null=True)
    date_of_birth = serializers.DateField(write_only=True, required=False, allow_null=True)
    residential_address = serializers.CharField(
        max_length=255, write_only=True, required=False, allow_blank=True
    )
    city = serializers.CharField(
        max_length=100, write_only=True, required=False, allow_blank=True
    )
    vehicle_type = serializers.ChoiceField(
        choices=DeliveryPartnerProfile.VehicleType.choices,
        default=DeliveryPartnerProfile.VehicleType.BIKE,
        write_only=True,
        required=False,
    )
    vehicle_number = serializers.CharField(
        max_length=30,
        write_only=True,
        required=False,
        allow_blank=True,
    )
    license_number = serializers.CharField(
        max_length=50,
        write_only=True,
        required=False,
        allow_blank=True,
    )
    license_document = serializers.FileField(write_only=True, required=False, allow_null=True)
    id_document_type = serializers.CharField(
        max_length=40, write_only=True, required=False, default="AADHAAR"
    )
    id_document_number = serializers.CharField(
        max_length=60, write_only=True, required=False, allow_blank=True
    )
    id_document = serializers.FileField(write_only=True, required=False, allow_null=True)
    bank_account_holder = serializers.CharField(
        max_length=120, write_only=True, required=False, allow_blank=True
    )
    bank_account_number = serializers.CharField(
        max_length=40, write_only=True, required=False, allow_blank=True
    )
    bank_ifsc_code = serializers.CharField(
        max_length=20, write_only=True, required=False, allow_blank=True
    )
    bank_name = serializers.CharField(
        max_length=100, write_only=True, required=False, allow_blank=True
    )

    class Meta(RegisterSerializer.Meta):
        fields = RegisterSerializer.Meta.fields + [
            "profile_photo",
            "date_of_birth",
            "residential_address",
            "city",
            "vehicle_type",
            "vehicle_number",
            "license_number",
            "license_document",
            "id_document_type",
            "id_document_number",
            "id_document",
            "bank_account_holder",
            "bank_account_number",
            "bank_ifsc_code",
            "bank_name",
        ]

    def validate_profile_photo(self, value):
        validate_uploaded_image(value)
        return value

    def validate_id_document(self, value):
        validate_uploaded_document(value)
        return value

    def validate_license_document(self, value):
        validate_uploaded_document(value)
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        vehicle_type = attrs.get("vehicle_type", DeliveryPartnerProfile.VehicleType.BIKE)
        if vehicle_type != DeliveryPartnerProfile.VehicleType.BICYCLE:
            if not (attrs.get("vehicle_number") or "").strip():
                raise serializers.ValidationError(
                    {"vehicle_number": "Vehicle registration number is required for motorized vehicles."}
                )
        return attrs

    def create(self, validated_data):
        profile_fields = {
            "profile_photo": validated_data.pop("profile_photo", None),
            "date_of_birth": validated_data.pop("date_of_birth", None),
            "residential_address": validated_data.pop("residential_address", "").strip(),
            "city": validated_data.pop("city", "").strip(),
            "vehicle_type": validated_data.pop(
                "vehicle_type", DeliveryPartnerProfile.VehicleType.BIKE
            ),
            "vehicle_number": validated_data.pop("vehicle_number", "").strip().upper(),
            "license_number": validated_data.pop("license_number", "").strip().upper(),
            "license_document": validated_data.pop("license_document", None),
            "id_document_type": validated_data.pop("id_document_type", "AADHAAR").strip(),
            "id_document_number": validated_data.pop("id_document_number", "").strip(),
            "id_document": validated_data.pop("id_document", None),
            "bank_account_holder": validated_data.pop("bank_account_holder", "").strip(),
            "bank_account_number": validated_data.pop("bank_account_number", "").strip(),
            "bank_ifsc_code": validated_data.pop("bank_ifsc_code", "").strip().upper(),
            "bank_name": validated_data.pop("bank_name", "").strip(),
        }

        with transaction.atomic():
            user = super().create(validated_data)
            DeliveryPartnerProfile.objects.create(
                user=user,
                is_online=False,
                is_verified=False,
                verification_status=DeliveryPartnerProfile.VerificationStatus.PENDING,
                **profile_fields,
            )
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """JWT login serializer supporting username or email and returning user profile info."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["username"] = user.username
        token["role"] = user.role
        token["is_superuser"] = user.is_superuser
        return token

    def validate(self, attrs):
        identifier = (attrs.get(self.username_field) or "").strip()
        if identifier and not User.objects.filter(username=identifier).exists():
            matched = User.objects.filter(email__iexact=identifier).first()
            if matched is not None:
                attrs[self.username_field] = matched.username

        data = super().validate(attrs)
        data["user"] = UserProfileSerializer(self.user).data
        return data


class LogoutSerializer(serializers.Serializer):
    """Serializer expecting a refresh token to blacklist on logout."""

    refresh = serializers.CharField(required=True)


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for changing the current authenticated user's password."""

    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(
        write_only=True,
        validators=[validate_password],
    )
    confirm_password = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "New passwords do not match."}
            )
        return attrs


class PasswordResetRequestSerializer(serializers.Serializer):
    """Serializer for initiating a password reset email."""

    email = serializers.EmailField(required=True)


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Serializer for validating uid/token and applying a new password."""

    uid = serializers.CharField(required=True)
    token = serializers.CharField(required=True)
    new_password = serializers.CharField(
        write_only=True,
        validators=[validate_password],
    )
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "New passwords do not match."}
            )

        try:
            user_id = force_str(urlsafe_base64_decode(attrs["uid"]))
            user = User.objects.get(pk=user_id, is_active=True)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            raise serializers.ValidationError(
                {"token": "Invalid or expired password reset link."}
            )

        if not default_token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError(
                {"token": "Invalid or expired password reset link."}
            )

        attrs["user"] = user
        return attrs


class AdminUserCreateSerializer(serializers.ModelSerializer):
    """Platform Admin serializer for creating users with any role."""

    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password],
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "phone",
            "role",
            "admin_level",
            "is_active",
            "date_joined",
            "password",
        ]
        read_only_fields = ["id", "date_joined"]

    def validate_email(self, value):
        return _validate_unique_email(value)

    def create(self, validated_data):
        password = validated_data.pop("password")
        with transaction.atomic():
            user = User.objects.create_user(password=password, **validated_data)
            if user.role == User.Role.DELIVERY:
                DeliveryPartnerProfile.objects.get_or_create(
                    user=user,
                    defaults={
                        "is_verified": True,
                        "verification_status": DeliveryPartnerProfile.VerificationStatus.APPROVED,
                    },
                )
        return user


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    """Platform Admin serializer for updating user role, active status, or delivery verification."""

    delivery_profile = DeliveryPartnerProfileSerializer(read_only=True)
    delivery_verified = serializers.BooleanField(write_only=True, required=False)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "phone",
            "role",
            "admin_level",
            "is_active",
            "suspension_reason",
            "is_superuser",
            "date_joined",
            "delivery_profile",
            "delivery_verified",
        ]
        read_only_fields = [
            "id",
            "username",
            "email",
            "is_superuser",
            "date_joined",
            "delivery_profile",
        ]

    def validate_is_active(self, value):
        request = self.context.get("request")
        if (
            request is not None
            and self.instance is not None
            and self.instance.pk == request.user.pk
            and value is False
        ):
            raise serializers.ValidationError(
                "You cannot deactivate your own account."
            )
        return value

    def update(self, instance, validated_data):
        delivery_verified = validated_data.pop("delivery_verified", None)
        user = super().update(instance, validated_data)
        if user.role == User.Role.DELIVERY:
            profile, _ = DeliveryPartnerProfile.objects.get_or_create(user=user)
            if delivery_verified is not None:
                profile.verification_status = (
                    DeliveryPartnerProfile.VerificationStatus.APPROVED
                    if delivery_verified
                    else DeliveryPartnerProfile.VerificationStatus.PENDING
                )
                profile.save()
        return user
