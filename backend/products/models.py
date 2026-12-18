from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify

from config.validators import validate_uploaded_image
from menu.models import Category
from restaurants.models import Restaurant


class Product(models.Model):
    """Food item belonging to a specific restaurant and optional food category."""

    class DietaryType(models.TextChoices):
        VEG = "VEG", "Vegetarian"
        NON_VEG = "NON_VEG", "Non-Vegetarian"
        EGGETARIAN = "EGGETARIAN", "Eggetarian"
        VEGAN = "VEGAN", "Vegan"

    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        related_name="products",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )

    name = models.CharField(max_length=150, db_index=True)
    slug = models.SlugField(max_length=180, blank=True, db_index=True)
    description = models.TextField(blank=True)
    ingredients = models.TextField(blank=True)
    image = models.ImageField(
        upload_to="products/",
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    discounted_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
    )

    dietary_type = models.CharField(
        max_length=20,
        choices=DietaryType.choices,
        default=DietaryType.VEG,
        db_index=True,
    )
    is_available = models.BooleanField(default=True, db_index=True)
    is_bestseller = models.BooleanField(default=False, db_index=True)
    is_featured = models.BooleanField(default=False, db_index=True)
    preparation_time_minutes = models.PositiveIntegerField(
        default=20,
        validators=[MinValueValidator(1), MaxValueValidator(180)],
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_bestseller", "-is_featured", "name"]
        indexes = [
            models.Index(fields=["restaurant", "is_available"]),
            models.Index(fields=["category", "is_available"]),
            models.Index(fields=["dietary_type", "is_available"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["restaurant", "slug"],
                name="unique_product_slug_per_restaurant",
            )
        ]

    def clean(self):
        if self.discounted_price is not None and self.price is not None:
            if self.discounted_price >= self.price:
                raise ValidationError(
                    {"discounted_price": "Discounted price must be lower than the regular price."}
                )

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "dish"
            candidate = base_slug
            counter = 1
            while (
                Product.objects.filter(restaurant=self.restaurant, slug=candidate)
                .exclude(pk=self.pk)
                .exists()
            ):
                candidate = f"{base_slug}-{counter}"
                counter += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    @property
    def effective_price(self):
        if self.discounted_price is not None and self.discounted_price < self.price:
            return self.discounted_price
        return self.price

    @property
    def discount_percentage(self):
        if (
            self.discounted_price is not None
            and self.price > 0
            and self.discounted_price < self.price
        ):
            pct = ((self.price - self.discounted_price) / self.price) * Decimal("100")
            return int(round(pct))
        return 0

    def __str__(self):
        return f"{self.name} — {self.restaurant.name}"
