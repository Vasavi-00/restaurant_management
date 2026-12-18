from decimal import Decimal, ROUND_HALF_UP
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_date
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import DeliveryPartnerProfile
from accounts.permissions import (
    IsAdminRole,
    IsCustomerRole,
    IsDeliveryRole,
    IsRestaurantPartnerRole,
)
from addresses.models import Address
from cart.models import Cart
from delivery.models import DeliveryAssignment
from delivery.views import assign_order_to_partner
from notifications.services import notify_order_status
from payments.models import PaymentTransaction
from restaurants.models import Restaurant
from .models import Order, OrderItem, OrderStatusHistory
from .serializers import (
    AdminAssignDeliverySerializer,
    CheckoutSerializer,
    DeliveryOrderStatusSerializer,
    OrderCancelSerializer,
    OrderSerializer,
    PartnerOrderStatusSerializer,
)


User = get_user_model()


class CustomerOrderListView(generics.ListAPIView):
    """List the logged-in customer's active or past orders."""

    serializer_class = OrderSerializer
    permission_classes = [IsCustomerRole]

    def get_queryset(self):
        qs = (
            Order.objects.select_related(
                "restaurant", "delivery_partner", "delivery_partner__delivery_profile"
            )
            .prefetch_related("items", "status_history")
            .filter(customer=self.request.user)
        )
        scope = self.request.query_params.get("scope")
        terminal_statuses = [
            Order.Status.DELIVERED,
            Order.Status.CANCELLED,
            Order.Status.REJECTED,
            Order.Status.FAILED,
        ]
        if scope == "active":
            qs = qs.exclude(status__in=terminal_statuses)
        elif scope == "history":
            qs = qs.filter(status__in=terminal_statuses)
        return qs


class CustomerOrderDetailView(generics.RetrieveAPIView):
    """Retrieve full tracking & item details for a single customer-owned order."""

    serializer_class = OrderSerializer
    permission_classes = [IsCustomerRole]
    lookup_field = "order_number"

    def get_queryset(self):
        return Order.objects.select_related(
            "restaurant", "delivery_partner", "delivery_partner__delivery_profile"
        ).prefetch_related("items", "status_history").filter(customer=self.request.user)


class CheckoutView(APIView):
    """Create an order atomically from the customer's server-validated cart and saved address."""

    permission_classes = [IsCustomerRole]

    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        idempotency_key = (serializer.validated_data.get("idempotency_key") or "").strip() or None
        if idempotency_key:
            existing = Order.objects.filter(
                customer=request.user, idempotency_key=idempotency_key
            ).first()
            if existing is not None:
                return Response(
                    OrderSerializer(existing).data,
                    status=status.HTTP_200_OK,
                )

        payment_method = serializer.validated_data["payment_method"]
        try:
            from platform_ops.models import PlatformSettings

            ps = PlatformSettings.get_solo()
            if payment_method == Order.PaymentMethod.COD and not ps.allow_cod:
                return Response(
                    {"detail": "Cash on Delivery is currently disabled by platform policy."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if payment_method == Order.PaymentMethod.RAZORPAY and not ps.allow_online_payment:
                return Response(
                    {"detail": "Online payments are currently disabled by platform policy."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        except Exception:
            pass

        if payment_method == Order.PaymentMethod.RAZORPAY:
            if not getattr(settings, "RAZORPAY_KEY_ID", "") or not getattr(
                settings, "RAZORPAY_KEY_SECRET", ""
            ):
                return Response(
                    {
                        "detail": (
                            "Online payment (Razorpay) is not configured on the server yet. "
                            "Please select Cash on Delivery or configure RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        address = Address.objects.filter(
            pk=serializer.validated_data["address_id"],
            user=request.user,
        ).first()
        if address is None:
            return Response(
                {"detail": "Selected delivery address was not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        with transaction.atomic():
            cart = (
                Cart.objects.select_for_update()
                .select_related("restaurant", "coupon")
                .filter(user=request.user)
                .first()
            )
            if cart is None or not cart.items.exists() or cart.restaurant is None:
                return Response(
                    {"detail": "Your cart is empty."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            restaurant = cart.restaurant
            if (
                not restaurant.is_active
                or restaurant.approval_status != Restaurant.ApprovalStatus.APPROVED
                or not restaurant.is_open
                or not restaurant.is_delivery_available
            ):
                return Response(
                    {"detail": f"{restaurant.name} is not currently accepting delivery orders."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Validate delivery area/city match
            if address.city.strip().lower() != restaurant.city.strip().lower():
                return Response(
                    {
                        "detail": (
                            f"{restaurant.name} delivers in {restaurant.city}, "
                            f"but your selected address is in {address.city}. "
                            "Please choose an address in the same city."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            cart_items = list(cart.items.select_related("product"))
            unavailable = [item.product.name for item in cart_items if not item.product.is_available]
            if unavailable:
                return Response(
                    {
                        "detail": (
                            f"Remove unavailable item(s) before checkout: {', '.join(unavailable)}."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            totals = cart.calculate_totals()
            if totals["subtotal"] < restaurant.minimum_order_amount:
                return Response(
                    {
                        "detail": (
                            f"Minimum order amount for {restaurant.name} is "
                            f"₹{restaurant.minimum_order_amount}."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            applied_coupon = None
            if cart.coupon is not None:
                try:
                    cart.coupon.validate_eligibility(
                        totals["subtotal"], restaurant=restaurant
                    )
                    applied_coupon = cart.coupon
                except DjangoValidationError as exc:
                    msg = exc.messages[0] if exc.messages else str(exc)
                    return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)

            address_snapshot = {
                "label": address.label,
                "full_name": address.full_name,
                "phone": address.phone,
                "house_number": address.house_number,
                "street": address.street,
                "area": address.area,
                "city": address.city,
                "state": address.state,
                "postal_code": address.postal_code,
                "formatted_address": address.formatted_address,
            }

            commission_rate = restaurant.commission_percentage or Decimal("15.00")
            commission_amt = (
                totals["subtotal"] * commission_rate / Decimal("100")
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            rest_earning = max(totals["subtotal"] - commission_amt, Decimal("0.00"))

            order = Order.objects.create(
                customer=request.user,
                restaurant=restaurant,
                delivery_address=address,
                delivery_address_snapshot=address_snapshot,
                delivery_instructions=serializer.validated_data["delivery_instructions"].strip(),
                coupon=applied_coupon,
                coupon_code=applied_coupon.code if applied_coupon else "",
                subtotal=totals["subtotal"],
                discount_amount=totals["discount_amount"],
                tax_amount=totals["tax_amount"],
                delivery_fee=totals["delivery_fee"],
                platform_fee=totals["platform_fee"],
                final_total=totals["final_total"],
                commission_rate_snapshot=commission_rate,
                commission_amount=commission_amt,
                restaurant_earning=rest_earning,
                payment_method=payment_method,
                payment_status=Order.PaymentStatus.PENDING,
                status=Order.Status.PENDING,
                estimated_delivery_minutes=restaurant.estimated_delivery_minutes,
                idempotency_key=idempotency_key,
            )

            OrderItem.objects.bulk_create(
                [
                    OrderItem(
                        order=order,
                        product=item.product,
                        product_name_snapshot=item.product.name,
                        dietary_type_snapshot=item.product.dietary_type,
                        unit_price_snapshot=item.product.effective_price,
                        quantity=item.quantity,
                        item_subtotal=item.item_subtotal,
                    )
                    for item in cart_items
                ]
            )

            OrderStatusHistory.objects.create(
                order=order,
                status=Order.Status.PENDING,
                note="Order placed by customer.",
                changed_by=request.user,
            )

            PaymentTransaction.objects.create(
                order=order,
                customer=request.user,
                payment_method=payment_method,
                amount=order.final_total,
                status=PaymentTransaction.Status.PENDING,
            )

            if applied_coupon is not None:
                applied_coupon.used_count = F("used_count") + 1
                applied_coupon.save(update_fields=["used_count"])

            # Clear cart after order snapshot is safely persisted
            cart.items.all().delete()
            cart.restaurant = None
            cart.coupon = None
            cart.save(update_fields=["restaurant", "coupon", "updated_at"])

            notify_order_status(order, Order.Status.PENDING)

        order.refresh_from_db()
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class CustomerOrderCancelView(APIView):
    """Allow customer to cancel an eligible order (PENDING or CONFIRMED) with a reason."""

    permission_classes = [IsCustomerRole]

    def post(self, request, order_number):
        order = get_object_or_404(
            Order.objects.select_related("restaurant"),
            order_number=order_number,
            customer=request.user,
        )
        if not order.can_cancel:
            return Response(
                {
                    "detail": (
                        f"Orders in '{order.get_status_display()}' stage can no longer be cancelled."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = OrderCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data["reason"].strip()

        with transaction.atomic():
            order.status = Order.Status.CANCELLED
            order.cancellation_reason = reason
            if order.payment_status == Order.PaymentStatus.PAID:
                order.payment_status = Order.PaymentStatus.REFUNDED
                PaymentTransaction.objects.filter(
                    order=order, status=PaymentTransaction.Status.PAID
                ).update(status=PaymentTransaction.Status.REFUNDED)
            order.save(update_fields=["status", "cancellation_reason", "payment_status", "updated_at"])

            OrderStatusHistory.objects.create(
                order=order,
                status=Order.Status.CANCELLED,
                note=f"Cancelled by customer: {reason}",
                changed_by=request.user,
            )
            notify_order_status(order, Order.Status.CANCELLED)

        return Response(OrderSerializer(order).data)


class PartnerOrderListView(generics.ListAPIView):
    """List orders belonging strictly to the logged-in Restaurant Partner's restaurant."""

    serializer_class = OrderSerializer
    permission_classes = [IsRestaurantPartnerRole]

    def get_queryset(self):
        return (
            Order.objects.select_related("restaurant", "customer", "delivery_partner")
            .prefetch_related("items", "status_history")
            .filter(restaurant__owner=self.request.user)
        )


class PartnerOrderStatusUpdateView(APIView):
    """Allow Restaurant Partner to accept, reject, prepare, or mark ready their own orders."""

    permission_classes = [IsRestaurantPartnerRole]

    def post(self, request, order_number):
        order = get_object_or_404(
            Order.objects.select_related("restaurant", "customer"),
            order_number=order_number,
        )
        if order.restaurant.owner_id != request.user.id:
            raise PermissionDenied("You cannot manage orders for another restaurant.")

        serializer = PartnerOrderStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target_status = serializer.validated_data["status"]
        reason = serializer.validated_data.get("reason", "").strip()

        if not order.can_transition_to(target_status):
            return Response(
                {
                    "detail": (
                        f"Cannot transition order from {order.status} to {target_status}."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            order.status = target_status
            if target_status == Order.Status.REJECTED:
                order.rejection_reason = reason or "Rejected by restaurant."
                if order.payment_status == Order.PaymentStatus.PAID:
                    order.payment_status = Order.PaymentStatus.REFUNDED
                    PaymentTransaction.objects.filter(
                        order=order, status=PaymentTransaction.Status.PAID
                    ).update(status=PaymentTransaction.Status.REFUNDED)
            order.save()

            OrderStatusHistory.objects.create(
                order=order,
                status=target_status,
                note=reason or f"Updated to {order.get_status_display()} by restaurant.",
                changed_by=request.user,
            )
            notify_order_status(order, target_status)

        return Response(OrderSerializer(order).data)


class DeliveryOrderListView(generics.ListAPIView):
    """List deliveries assigned strictly to the logged-in Delivery Partner."""

    serializer_class = OrderSerializer
    permission_classes = [IsDeliveryRole]

    def get_queryset(self):
        return (
            Order.objects.select_related("restaurant", "customer", "delivery_partner")
            .prefetch_related("items", "status_history")
            .filter(delivery_partner=self.request.user)
        )


class DeliveryOrderStatusUpdateView(APIView):
    """Allow assigned Delivery Partner to advance delivery lifecycle statuses."""

    permission_classes = [IsDeliveryRole]

    def post(self, request, order_number):
        order = get_object_or_404(
            Order.objects.select_related("restaurant", "customer"),
            order_number=order_number,
        )
        if order.delivery_partner_id != request.user.id:
            raise PermissionDenied("This order is not assigned to you.")

        serializer = DeliveryOrderStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target_status = serializer.validated_data["status"]
        note = serializer.validated_data.get("note", "").strip()

        if not order.can_transition_to(target_status):
            return Response(
                {
                    "detail": (
                        f"Cannot transition order from {order.status} to {target_status}."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            order.status = target_status
            if (
                target_status == Order.Status.DELIVERED
                and order.payment_method == Order.PaymentMethod.COD
                and order.payment_status == Order.PaymentStatus.PENDING
            ):
                order.payment_status = Order.PaymentStatus.PAID
                PaymentTransaction.objects.filter(
                    order=order, payment_method=Order.PaymentMethod.COD
                ).update(status=PaymentTransaction.Status.PAID)
            order.save()

            DeliveryAssignment.objects.filter(
                order=order,
                delivery_partner=request.user,
                status__in=DeliveryAssignment.ACTIVE_STATUSES,
            ).update(status=target_status)

            OrderStatusHistory.objects.create(
                order=order,
                status=target_status,
                note=note or f"Marked {order.get_status_display()} by delivery partner.",
                changed_by=request.user,
            )
            notify_order_status(order, target_status)

        return Response(OrderSerializer(order).data)


class AdminOrderListView(generics.ListAPIView):
    """Platform Admin view of all platform orders with search and multi-field filtering."""

    serializer_class = OrderSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        qs = Order.objects.select_related(
            "restaurant", "customer", "delivery_partner"
        ).prefetch_related("items", "status_history")

        search = (self.request.query_params.get("search") or "").strip()
        order_status = (self.request.query_params.get("status") or "").strip()
        payment_status = (self.request.query_params.get("payment_status") or "").strip()
        restaurant_id = (self.request.query_params.get("restaurant") or "").strip()
        customer_id = (self.request.query_params.get("customer") or "").strip()
        partner_id = (self.request.query_params.get("delivery_partner") or "").strip()
        start_date = parse_date(self.request.query_params.get("start_date") or "")
        end_date = parse_date(self.request.query_params.get("end_date") or "")

        if search:
            qs = qs.filter(
                Q(order_number__icontains=search)
                | Q(customer__username__icontains=search)
                | Q(restaurant__name__icontains=search)
            )
        if order_status:
            qs = qs.filter(status=order_status.upper())
        if payment_status:
            qs = qs.filter(payment_status=payment_status.upper())
        if restaurant_id and restaurant_id.isdigit():
            qs = qs.filter(restaurant_id=int(restaurant_id))
        if customer_id and customer_id.isdigit():
            qs = qs.filter(customer_id=int(customer_id))
        if partner_id and partner_id.isdigit():
            qs = qs.filter(delivery_partner_id=int(partner_id))
        if start_date:
            qs = qs.filter(created_at__date__gte=start_date)
        if end_date:
            qs = qs.filter(created_at__date__lte=end_date)
        return qs


class AdminOrderOverrideStatusView(APIView):
    """Platform Admin status update/override enforcing business rules, reason, and audit trail."""

    permission_classes = [IsAdminRole]

    def post(self, request, order_number):
        order = get_object_or_404(
            Order.objects.select_related("restaurant", "customer"),
            order_number=order_number,
        )
        target_status = str(request.data.get("status") or "").strip().upper()
        reason = str(request.data.get("reason") or "").strip()

        if order.status == Order.Status.DELIVERED:
            return Response(
                {"detail": "Completed (DELIVERED) orders cannot be modified."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if target_status not in Order.Status.values:
            return Response(
                {"detail": f"Invalid target order status '{target_status}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not reason:
            return Response(
                {"detail": "Please provide an administrative reason for this status action."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        admin_allowed = order.can_transition_to(target_status) or (
            target_status in {Order.Status.CANCELLED, Order.Status.FAILED}
            and order.status not in {Order.Status.DELIVERED, Order.Status.CANCELLED, Order.Status.REJECTED}
        )
        if not admin_allowed:
            return Response(
                {"detail": f"Cannot transition order from {order.status} to {target_status}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        previous_status = order.status
        with transaction.atomic():
            order.status = target_status
            if target_status in {Order.Status.CANCELLED, Order.Status.REJECTED}:
                if target_status == Order.Status.CANCELLED:
                    order.cancellation_reason = f"Admin override: {reason}"
                else:
                    order.rejection_reason = f"Admin override: {reason}"
                if order.payment_status == Order.PaymentStatus.PAID:
                    order.payment_status = Order.PaymentStatus.REFUNDED
                    PaymentTransaction.objects.filter(
                        order=order, status=PaymentTransaction.Status.PAID
                    ).update(status=PaymentTransaction.Status.REFUNDED)
            order.save()

            OrderStatusHistory.objects.create(
                order=order,
                status=target_status,
                note=f"Admin action ({previous_status} -> {target_status}): {reason}",
                changed_by=request.user,
            )
            notify_order_status(order, target_status)
            from platform_ops.services import log_admin_action

            log_admin_action(
                request.user,
                "ORDER_STATUS_OVERRIDE",
                "Order",
                order.order_number,
                f"Order {order.order_number}: {previous_status} -> {target_status}. Reason: {reason}",
                metadata={"from": previous_status, "to": target_status, "reason": reason},
                request=request,
            )

        return Response(OrderSerializer(order, context={"request": request}).data)


class AdminAssignDeliveryView(APIView):
    """Platform Admin endpoint to assign an active Delivery Partner to an order."""

    permission_classes = [IsAdminRole]

    def post(self, request, order_number):
        order = get_object_or_404(Order, order_number=order_number)
        serializer = AdminAssignDeliverySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        partner = User.objects.filter(
            pk=serializer.validated_data["delivery_partner_id"],
            role=User.Role.DELIVERY,
            is_active=True,
        ).first()
        if partner is None:
            return Response(
                {"detail": "Active Delivery Partner not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        profile, _ = DeliveryPartnerProfile.objects.get_or_create(user=partner)
        if not profile.is_verified:
            return Response(
                {"detail": "Only verified Delivery Partners can be assigned orders."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        assign_order_to_partner(order, partner, actor=request.user)
        order.refresh_from_db()
        return Response(OrderSerializer(order, context={"request": request}).data)
