from decimal import Decimal
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify

from config.validators import validate_uploaded_document, validate_uploaded_image


class Restaurant(models.Model):
    """Restaurant profile, location, operating hours, approval, and delivery settings."""

    class ApprovalStatus(models.TextChoices):
        PENDING = "PENDING", "Pending Approval"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        DOCS_REQUESTED = "DOCS_REQUESTED", "Additional Documents Requested"
        SUSPENDED = "SUSPENDED", "Suspended"

    name = models.CharField(max_length=150, db_index=True)
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    tagline = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    cuisine_types = models.CharField(
        max_length=255,
        help_text="Comma-separated cuisines, e.g. North Indian, Biryani, Chinese",
    )

    logo = models.ImageField(
        upload_to="restaurants/logos/",
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )
    cover_image = models.ImageField(
        upload_to="restaurants/covers/",
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )

    # Location & future geocoding fields
    address = models.CharField(max_length=255)
    area = models.CharField(max_length=120, db_index=True)
    city = models.CharField(max_length=100, db_index=True)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )

    # Contact & hours
    contact_number = models.CharField(max_length=20)
    email = models.EmailField()
    opening_time = models.TimeField()
    closing_time = models.TimeField()

    # Operations & pricing
    is_open = models.BooleanField(default=True, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    is_delivery_available = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False, db_index=True)
    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.APPROVED,
        db_index=True,
    )
    fssai_license_number = models.CharField(max_length=60, blank=True)
    gst_number = models.CharField(max_length=40, blank=True)
    verification_document = models.FileField(
        upload_to="restaurants/documents/",
        blank=True,
        null=True,
        validators=[validate_uploaded_document],
    )
    verification_notes = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)
    commission_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("15.00"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("50.00"))],
    )
    estimated_delivery_minutes = models.PositiveIntegerField(
        default=30,
        validators=[MinValueValidator(5), MaxValueValidator(180)],
    )
    minimum_order_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    delivery_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    average_cost_for_two = models.PositiveIntegerField(default=400)

    # Aggregated rating (updated from real customer reviews)
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("5.00"))],
    )
    total_ratings = models.PositiveIntegerField(default=0)

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_restaurants",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_featured", "-rating", "name"]
        indexes = [
            models.Index(fields=["city", "area", "is_active"]),
            models.Index(fields=["is_active", "is_open"]),
            models.Index(fields=["approval_status", "is_active"]),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "restaurant"
            candidate = base_slug
            counter = 1
            while Restaurant.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate = f"{base_slug}-{counter}"
                counter += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    @property
    def cuisine_list(self):
        return [item.strip() for item in self.cuisine_types.split(",") if item.strip()]

    def __str__(self):
        return f"{self.name} ({self.area}, {self.city})"
