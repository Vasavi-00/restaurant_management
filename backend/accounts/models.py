from django.contrib.auth.models import AbstractUser
from django.db import models

from config.validators import validate_uploaded_document, validate_uploaded_image


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "CUSTOMER", "Customer"
        RESTAURANT = "RESTAURANT", "Restaurant Partner"
        DELIVERY = "DELIVERY", "Delivery Partner"
        ADMIN = "ADMIN", "Platform Admin"

    class AdminLevel(models.TextChoices):
        SUPERADMIN = "SUPERADMIN", "Super Admin"
        OPERATIONS = "OPERATIONS", "Operations Manager"
        SUPPORT = "SUPPORT", "Support & Moderation"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CUSTOMER,
    )

    admin_level = models.CharField(
        max_length=20,
        choices=AdminLevel.choices,
        default=AdminLevel.SUPERADMIN,
        blank=True,
    )

    phone = models.CharField(
        max_length=15,
        blank=True,
    )

    suspension_reason = models.TextField(blank=True)

    def __str__(self):
        return self.username


class DeliveryPartnerProfile(models.Model):
    """Operational availability, KYC verification, vehicle, and bank details for Delivery Partners."""

    class VehicleType(models.TextChoices):
        BIKE = "BIKE", "Motorcycle"
        SCOOTER = "SCOOTER", "Scooter"
        BICYCLE = "BICYCLE", "Bicycle"
        CAR = "CAR", "Car"

    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending Verification"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        DOCS_REQUESTED = "DOCS_REQUESTED", "Additional Documents Requested"
        SUSPENDED = "SUSPENDED", "Suspended"

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="delivery_profile",
    )

    # Personal & KYC
    profile_photo = models.ImageField(
        upload_to="delivery/photos/",
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )
    date_of_birth = models.DateField(null=True, blank=True)
    residential_address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True, db_index=True)

    # Vehicle & License
    vehicle_type = models.CharField(
        max_length=20,
        choices=VehicleType.choices,
        default=VehicleType.BIKE,
    )
    vehicle_number = models.CharField(max_length=30, blank=True)
    license_number = models.CharField(max_length=50, blank=True)
    license_document = models.FileField(
        upload_to="delivery/licenses/",
        blank=True,
        null=True,
        validators=[validate_uploaded_document],
    )

    # Identity Document
    id_document_type = models.CharField(max_length=40, blank=True, default="AADHAAR")
    id_document_number = models.CharField(max_length=60, blank=True)
    id_document = models.FileField(
        upload_to="delivery/documents/",
        blank=True,
        null=True,
        validators=[validate_uploaded_document],
    )

    # Bank Settlement Details
    bank_account_holder = models.CharField(max_length=120, blank=True)
    bank_account_number = models.CharField(max_length=40, blank=True)
    bank_ifsc_code = models.CharField(max_length=20, blank=True)
    bank_name = models.CharField(max_length=100, blank=True)

    # Operational & Verification State
    is_online = models.BooleanField(default=False, db_index=True)
    is_verified = models.BooleanField(default=False, db_index=True)
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
        db_index=True,
    )
    verification_notes = models.TextField(blank=True)

    # Genuine GPS coordinates (updated only during active deliveries)
    last_latitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True
    )
    last_longitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True
    )
    last_location_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.is_verified = self.verification_status == self.VerificationStatus.APPROVED
        if not self.is_verified or not self.user.is_active:
            self.is_online = False
        super().save(*args, **kwargs)

    def __str__(self):
        status_label = "Online" if self.is_online else "Offline"
        return f"{self.user.username} ({self.vehicle_type} - {self.verification_status} / {status_label})"
