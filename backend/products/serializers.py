from decimal import Decimal
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from config.validators import validate_uploaded_image
from restaurants.models import Restaurant
from .models import Product


class ProductPublicSerializer(serializers.ModelSerializer):
    """Public serializer for menu items and food discovery cards."""

    restaurant_id = serializers.IntegerField(source="restaurant.id", read_only=True)
    restaurant_name = serializers.CharField(source="restaurant.name", read_only=True)
    restaurant_slug = serializers.CharField(source="restaurant.slug", read_only=True)
    restaurant_city = serializers.CharField(source="restaurant.city", read_only=True)
    restaurant_area = serializers.CharField(source="restaurant.area", read_only=True)
    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
        default=None,
    )
    category_slug = serializers.CharField(
        source="category.slug",
        read_only=True,
        default=None,
    )
    effective_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True,
    )
    discount_percentage = serializers.IntegerField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "restaurant_id",
            "restaurant_name",
            "restaurant_slug",
            "restaurant_city",
            "restaurant_area",
            "category",
            "category_name",
            "category_slug",
            "name",
            "slug",
            "description",
            "ingredients",
            "image",
            "price",
            "discounted_price",
            "effective_price",
            "discount_percentage",
            "dietary_type",
            "is_available",
            "is_bestseller",
            "is_featured",
            "preparation_time_minutes",
            "created_at",
        ]


class ProductWriteSerializer(serializers.ModelSerializer):
    """Shared serializer for creating and updating restaurant products."""

    restaurant_name = serializers.CharField(source="restaurant.name", read_only=True)
    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
        default=None,
    )
    effective_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True,
    )
    discount_percentage = serializers.IntegerField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "restaurant",
            "restaurant_name",
            "category",
            "category_name",
            "name",
            "slug",
            "description",
            "ingredients",
            "image",
            "price",
            "discounted_price",
            "effective_price",
            "discount_percentage",
            "dietary_type",
            "is_available",
            "is_bestseller",
            "is_featured",
            "preparation_time_minutes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "slug",
            "restaurant_name",
            "category_name",
            "effective_price",
            "discount_percentage",
            "created_at",
            "updated_at",
        ]

    def validate_image(self, value):
        validate_uploaded_image(value)
        return value

    def validate_price(self, value):
        if value <= Decimal("0.00"):
            raise serializers.ValidationError("Price must be greater than zero.")
        return value

    def validate(self, attrs):
        price = attrs.get("price", getattr(self.instance, "price", None))
        discounted = attrs.get(
            "discounted_price",
            getattr(self.instance, "discounted_price", None),
        )
        if discounted is not None and price is not None and discounted >= price:
            raise serializers.ValidationError(
                {
                    "discounted_price": (
                        "Discounted price must be lower than the regular price."
                    )
                }
            )
        return attrs


class PartnerProductSerializer(ProductWriteSerializer):
    """Partner product serializer that automatically binds items to the partner's restaurant."""

    restaurant = serializers.PrimaryKeyRelatedField(
        queryset=Restaurant.objects.all(),
        required=False,
    )

    class Meta(ProductWriteSerializer.Meta):
        validators = []

    def _get_partner_restaurant(self):
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            raise PermissionDenied("Authentication required.")
        assigned = (
            Restaurant.objects.filter(owner=request.user).order_by("-created_at").first()
        )
        if assigned is None:
            raise serializers.ValidationError(
                {
                    "restaurant": (
                        "No restaurant is assigned to your account. Register or request restaurant assignment first."
                    )
                }
            )
        return assigned

    def validate_restaurant(self, value: Restaurant):
        request = self.context.get("request")
        if request is not None and value.owner_id != request.user.id:
            raise PermissionDenied(
                "You do not have permission to manage products for another restaurant."
            )
        return value

    def create(self, validated_data):
        assigned = self._get_partner_restaurant()
        requested_restaurant = validated_data.get("restaurant")
        if requested_restaurant is None:
            validated_data["restaurant"] = assigned
        elif requested_restaurant.owner_id != self.context["request"].user.id:
            raise PermissionDenied(
                "You do not have permission to add products to another restaurant."
            )
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data.pop("restaurant", None)
        return super().update(instance, validated_data)


class AIMenuPromptSerializer(serializers.Serializer):
    """Input serializer for generating menu items from a restaurant partner's prompt."""

    prompt = serializers.CharField(min_length=4, max_length=2000)
    auto_save = serializers.BooleanField(default=False)
    generate_images = serializers.BooleanField(default=True)


class AIMenuDishInputSerializer(serializers.Serializer):
    """Validation serializer for each AI-generated dish before committing to PostgreSQL."""

    name = serializers.CharField(max_length=150)
    category = serializers.PrimaryKeyRelatedField(
        queryset=Product._meta.get_field("category").related_model.objects.all(),
        required=False,
        allow_null=True,
    )
    description = serializers.CharField(required=False, allow_blank=True, default="")
    ingredients = serializers.CharField(required=False, allow_blank=True, default="")
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    discounted_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        allow_null=True,
    )
    dietary_type = serializers.ChoiceField(
        choices=Product.DietaryType.choices,
        default=Product.DietaryType.VEG,
    )
    preparation_time_minutes = serializers.IntegerField(min_value=1, max_value=180, default=20)
    is_bestseller = serializers.BooleanField(default=False)
    is_available = serializers.BooleanField(default=True)

    def validate_price(self, value):
        if value <= Decimal("0.00"):
            raise serializers.ValidationError("Price must be greater than zero.")
        return value

    def validate(self, attrs):
        discounted = attrs.get("discounted_price")
        price = attrs.get("price")
        if discounted is not None and price is not None and discounted >= price:
            raise serializers.ValidationError(
                {"discounted_price": "Offer price must be lower than regular price."}
            )
        return attrs


class AIMenuCommitSerializer(serializers.Serializer):
    """Serializer for saving AI-generated dishes into the partner's assigned restaurant."""

    dishes = AIMenuDishInputSerializer(many=True, min_length=1, max_length=25)
    generate_images = serializers.BooleanField(default=True)
