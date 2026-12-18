from django.conf import settings
from django.db import models, transaction


class Address(models.Model):
    """Customer saved delivery address with optional coordinates for future geocoding."""

    class Label(models.TextChoices):
        HOME = "HOME", "Home"
        WORK = "WORK", "Work"
        OTHER = "OTHER", "Other"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="addresses",
    )
    label = models.CharField(
        max_length=20,
        choices=Label.choices,
        default=Label.HOME,
    )
    full_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    house_number = models.CharField(max_length=80)
    street = models.CharField(max_length=160)
    area = models.CharField(max_length=120, db_index=True)
    city = models.CharField(max_length=100, db_index=True)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    delivery_instructions = models.CharField(max_length=255, blank=True)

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
    is_default = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Addresses"
        ordering = ["-is_default", "-updated_at"]
        indexes = [
            models.Index(fields=["user", "is_default"]),
        ]

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if not self.pk and not Address.objects.filter(user=self.user).exists():
                self.is_default = True
            if self.is_default:
                Address.objects.filter(user=self.user, is_default=True).exclude(
                    pk=self.pk
                ).update(is_default=False)
            super().save(*args, **kwargs)

    @property
    def formatted_address(self):
        parts = [
            self.house_number,
            self.street,
            self.area,
            self.city,
            f"{self.state} {self.postal_code}".strip(),
        ]
        return ", ".join(part for part in parts if part)

    def __str__(self):
        return f"{self.label} - {self.area}, {self.city} ({self.user.username})"
