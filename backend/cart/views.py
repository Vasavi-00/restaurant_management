from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsCustomerRole
from coupons.models import Coupon
from products.models import Product
from restaurants.models import Restaurant
from .models import Cart, CartItem
from .serializers import (
    CartAddItemSerializer,
    CartApplyCouponSerializer,
    CartSerializer,
    CartUpdateItemSerializer,
)


def _get_or_create_customer_cart(user) -> Cart:
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


def _sync_cart_state_if_empty(cart: Cart) -> None:
    if not cart.items.exists():
        cart.restaurant = None
        cart.coupon = None
        cart.save(update_fields=["restaurant", "coupon", "updated_at"])


class CartDetailView(APIView):
    """Retrieve the logged-in customer's cart with recalculated server totals."""

    permission_classes = [IsCustomerRole]

    def get(self, request):
        cart = _get_or_create_customer_cart(request.user)
        return Response(CartSerializer(cart, context={"request": request}).data)


class CartAddItemView(APIView):
    """Add a dish to the customer's cart, enforcing single-restaurant cart isolation."""

    permission_classes = [IsCustomerRole]

    def post(self, request):
        serializer = CartAddItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product = get_object_or_404(
            Product.objects.select_related("restaurant"),
            pk=serializer.validated_data["product_id"],
        )
        restaurant = product.restaurant

        if (
            not restaurant.is_active
            or restaurant.approval_status != Restaurant.ApprovalStatus.APPROVED
        ):
            return Response(
                {"detail": "This restaurant is not currently accepting orders."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not restaurant.is_open or not restaurant.is_delivery_available:
            return Response(
                {"detail": f"{restaurant.name} is currently closed for delivery."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not product.is_available:
            return Response(
                {"detail": f"{product.name} is currently unavailable."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        quantity = serializer.validated_data["quantity"]
        replace_cart = serializer.validated_data["replace_cart"]

        with transaction.atomic():
            cart = _get_or_create_customer_cart(request.user)

            if (
                cart.restaurant_id is not None
                and cart.restaurant_id != restaurant.id
                and cart.items.exists()
            ):
                if not replace_cart:
                    return Response(
                        {
                            "code": "DIFFERENT_RESTAURANT",
                            "detail": (
                                f"Your cart already has items from {cart.restaurant.name}. "
                                f"Clear it to add items from {restaurant.name}?"
                            ),
                            "current_restaurant_name": cart.restaurant.name,
                            "new_restaurant_name": restaurant.name,
                        },
                        status=status.HTTP_409_CONFLICT,
                    )
                cart.items.all().delete()
                cart.coupon = None

            cart.restaurant = restaurant
            cart.save(update_fields=["restaurant", "coupon", "updated_at"])

            item, created = CartItem.objects.get_or_create(
                cart=cart,
                product=product,
                defaults={"quantity": quantity},
            )
            if not created:
                new_qty = min(item.quantity + quantity, 25)
                item.quantity = new_qty
                item.save(update_fields=["quantity", "updated_at"])

        cart.refresh_from_db()
        return Response(
            CartSerializer(cart, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )


class CartItemDetailView(APIView):
    """Update quantity or remove a line item from the customer's cart."""

    permission_classes = [IsCustomerRole]

    def patch(self, request, item_id):
        cart = _get_or_create_customer_cart(request.user)
        item = get_object_or_404(CartItem, pk=item_id, cart=cart)

        serializer = CartUpdateItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        qty = serializer.validated_data["quantity"]

        if qty == 0:
            item.delete()
        else:
            if not item.product.is_available:
                return Response(
                    {"detail": f"{item.product.name} is currently unavailable."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            item.quantity = qty
            item.save(update_fields=["quantity", "updated_at"])

        _sync_cart_state_if_empty(cart)
        cart.refresh_from_db()
        return Response(CartSerializer(cart, context={"request": request}).data)

    def delete(self, request, item_id):
        cart = _get_or_create_customer_cart(request.user)
        item = get_object_or_404(CartItem, pk=item_id, cart=cart)
        item.delete()
        _sync_cart_state_if_empty(cart)
        cart.refresh_from_db()
        return Response(CartSerializer(cart, context={"request": request}).data)


class CartApplyCouponView(APIView):
    """Validate and apply a coupon code to the customer's cart."""

    permission_classes = [IsCustomerRole]

    def post(self, request):
        cart = _get_or_create_customer_cart(request.user)
        if not cart.items.exists() or cart.restaurant is None:
            return Response(
                {"detail": "Add items to your cart before applying a coupon."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = CartApplyCouponSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data["code"].strip().upper()

        coupon = Coupon.objects.filter(code=code).first()
        if coupon is None:
            return Response(
                {"detail": f"Coupon code '{code}' was not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        totals = cart.calculate_totals()
        try:
            coupon.validate_eligibility(totals["subtotal"], restaurant=cart.restaurant)
        except DjangoValidationError as exc:
            msg = exc.messages[0] if exc.messages else str(exc)
            return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)

        cart.coupon = coupon
        cart.save(update_fields=["coupon", "updated_at"])
        return Response(CartSerializer(cart, context={"request": request}).data)


class CartRemoveCouponView(APIView):
    """Remove any applied coupon from the customer's cart."""

    permission_classes = [IsCustomerRole]

    def post(self, request):
        cart = _get_or_create_customer_cart(request.user)
        cart.coupon = None
        cart.save(update_fields=["coupon", "updated_at"])
        return Response(CartSerializer(cart, context={"request": request}).data)


class CartClearView(APIView):
    """Clear all items and coupon from the customer's cart."""

    permission_classes = [IsCustomerRole]

    def delete(self, request):
        cart = _get_or_create_customer_cart(request.user)
        cart.items.all().delete()
        _sync_cart_state_if_empty(cart)
        return Response(CartSerializer(cart, context={"request": request}).data)
