import base64
import hashlib
import hmac
import json
import urllib.error
import urllib.request
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole, IsCustomerRole
from orders.models import Order
from .models import PaymentTransaction


class PaymentTransactionSerializer(serializers.ModelSerializer):
    """Serializer for customer and admin payment history records."""

    order_number = serializers.CharField(source="order.order_number", read_only=True)
    restaurant_name = serializers.CharField(
        source="order.restaurant.name", read_only=True
    )
    customer_username = serializers.CharField(
        source="customer.username", read_only=True
    )

    class Meta:
        model = PaymentTransaction
        fields = [
            "id",
            "order",
            "order_number",
            "customer_username",
            "restaurant_name",
            "payment_method",
            "amount",
            "currency",
            "status",
            "gateway_order_id",
            "gateway_payment_id",
            "failure_reason",
            "paid_at",
            "created_at",
        ]


class PaymentConfigView(APIView):
    """Returns whether online Razorpay payments are enabled (never exposes secret)."""

    permission_classes = [AllowAny]

    def get(self, request):
        key_id = getattr(settings, "RAZORPAY_KEY_ID", "")
        key_secret = getattr(settings, "RAZORPAY_KEY_SECRET", "")
        cod_enabled = True
        online_allowed = True
        try:
            from platform_ops.models import PlatformSettings

            ps = PlatformSettings.get_solo()
            cod_enabled = ps.allow_cod
            online_allowed = ps.allow_online_payment
        except Exception:
            pass
        return Response(
            {
                "cod_enabled": cod_enabled,
                "razorpay_enabled": bool(online_allowed and key_id and key_secret),
                "razorpay_key_id": key_id if (online_allowed and key_id and key_secret) else None,
            }
        )


class CustomerPaymentHistoryView(generics.ListAPIView):
    """List payment transactions belonging strictly to the logged-in customer."""

    serializer_class = PaymentTransactionSerializer
    permission_classes = [IsCustomerRole]

    def get_queryset(self):
        return PaymentTransaction.objects.select_related(
            "order", "order__restaurant"
        ).filter(customer=self.request.user)


class AdminPaymentListView(generics.ListAPIView):
    """Platform Admin view of all payment transactions with status, method, and search filters."""

    serializer_class = PaymentTransactionSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        qs = PaymentTransaction.objects.select_related(
            "order", "order__restaurant", "customer"
        ).all()
        tx_status = (self.request.query_params.get("status") or "").strip()
        method = (self.request.query_params.get("payment_method") or "").strip()
        search = (self.request.query_params.get("search") or "").strip()
        if tx_status:
            qs = qs.filter(status=tx_status.upper())
        if method:
            qs = qs.filter(payment_method=method.upper())
        if search:
            qs = qs.filter(
                Q(order__order_number__icontains=search)
                | Q(gateway_payment_id__icontains=search)
                | Q(customer__username__icontains=search)
            )
        return qs


class RazorpayCreateOrderView(APIView):
    """Create a Razorpay gateway order on the server for a pending customer order."""

    permission_classes = [IsCustomerRole]

    def post(self, request):
        key_id = getattr(settings, "RAZORPAY_KEY_ID", "")
        key_secret = getattr(settings, "RAZORPAY_KEY_SECRET", "")
        if not key_id or not key_secret:
            return Response(
                {
                    "detail": (
                        "Razorpay credentials are not configured on the server. "
                        "Use Cash on Delivery or configure RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        order_number = request.data.get("order_number", "").strip()
        order = get_object_or_404(
            Order,
            order_number=order_number,
            customer=request.user,
        )
        if order.payment_status == Order.PaymentStatus.PAID:
            return Response(
                {"detail": "This order is already paid."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        amount_paise = int((order.final_total * Decimal("100")).quantize(Decimal("1")))
        auth_bytes = f"{key_id}:{key_secret}".encode("utf-8")
        auth_header = "Basic " + base64.b64encode(auth_bytes).decode("ascii")

        payload = json.dumps(
            {
                "amount": amount_paise,
                "currency": "INR",
                "receipt": order.order_number,
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            "https://api.razorpay.com/v1/orders",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": auth_header,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                gateway_data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            return Response(
                {"detail": f"Could not create Razorpay order: {exc}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        tx, _ = PaymentTransaction.objects.get_or_create(
            order=order,
            customer=request.user,
            defaults={
                "payment_method": Order.PaymentMethod.RAZORPAY,
                "amount": order.final_total,
            },
        )
        tx.gateway_order_id = gateway_data["id"]
        tx.status = PaymentTransaction.Status.CREATED
        tx.save(update_fields=["gateway_order_id", "status", "updated_at"])

        return Response(
            {
                "key_id": key_id,
                "gateway_order_id": gateway_data["id"],
                "amount": amount_paise,
                "currency": "INR",
                "order_number": order.order_number,
            }
        )


class RazorpayVerifyPaymentSerializer(serializers.Serializer):
    order_number = serializers.CharField(max_length=40)
    razorpay_order_id = serializers.CharField(max_length=120)
    razorpay_payment_id = serializers.CharField(max_length=120)
    razorpay_signature = serializers.CharField(max_length=255)


class RazorpayVerifyPaymentView(APIView):
    """Verify Razorpay HMAC-SHA256 payment signature server-side before marking PAID."""

    permission_classes = [IsCustomerRole]

    def post(self, request):
        key_secret = getattr(settings, "RAZORPAY_KEY_SECRET", "")
        if not key_secret:
            return Response(
                {"detail": "Razorpay secret is not configured on the server."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        serializer = RazorpayVerifyPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        order = get_object_or_404(
            Order,
            order_number=data["order_number"],
            customer=request.user,
        )

        tx = PaymentTransaction.objects.filter(
            order=order,
            gateway_order_id=data["razorpay_order_id"],
        ).first()
        if tx is None:
            return Response(
                {"detail": "Matching payment order not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        message = f"{data['razorpay_order_id']}|{data['razorpay_payment_id']}".encode(
            "utf-8"
        )
        expected_signature = hmac.new(
            key_secret.encode("utf-8"),
            message,
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected_signature, data["razorpay_signature"]):
            tx.status = PaymentTransaction.Status.FAILED
            tx.failure_reason = "Invalid payment signature."
            tx.save(update_fields=["status", "failure_reason", "updated_at"])
            order.payment_status = Order.PaymentStatus.FAILED
            order.save(update_fields=["payment_status", "updated_at"])
            return Response(
                {"detail": "Payment verification failed: invalid signature."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            now = timezone.now()
            tx.gateway_payment_id = data["razorpay_payment_id"]
            tx.gateway_signature = data["razorpay_signature"]
            tx.status = PaymentTransaction.Status.PAID
            tx.paid_at = now
            tx.save()

            order.payment_status = Order.PaymentStatus.PAID
            order.save(update_fields=["payment_status", "updated_at"])

        return Response(PaymentTransactionSerializer(tx).data)


class AdminPaymentRefundView(APIView):
    """Admin refund initiation preventing duplicates and calling Razorpay Refund API when online."""

    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        tx = get_object_or_404(
            PaymentTransaction.objects.select_related("order", "customer"), pk=pk
        )
        reason = str(request.data.get("reason") or "").strip() or "Admin initiated refund."

        if tx.status == PaymentTransaction.Status.REFUNDED:
            return Response(
                {"detail": "This payment has already been refunded."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if tx.status != PaymentTransaction.Status.PAID:
            return Response(
                {"detail": "Only PAID transactions are eligible for refund."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if tx.payment_method == Order.PaymentMethod.RAZORPAY:
            key_id = getattr(settings, "RAZORPAY_KEY_ID", "")
            key_secret = getattr(settings, "RAZORPAY_KEY_SECRET", "")
            if not key_id or not key_secret or not tx.gateway_payment_id:
                return Response(
                    {
                        "detail": (
                            "Online refund requires configured RAZORPAY credentials and a verified gateway_payment_id."
                        )
                    },
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
            amount_paise = int((tx.amount * Decimal("100")).quantize(Decimal("1")))
            auth_str = base64.b64encode(f"{key_id}:{key_secret}".encode("utf-8")).decode("utf-8")
            req = urllib.request.Request(
                f"https://api.razorpay.com/v1/payments/{tx.gateway_payment_id}/refund",
                data=json.dumps({"amount": amount_paise}).encode("utf-8"),
                headers={
                    "Authorization": f"Basic {auth_str}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="ignore")
                return Response(
                    {"detail": f"Gateway refund error: {err_body or exc.reason}"},
                    status=status.HTTP_502_BAD_GATEWAY,
                )
            except Exception as exc:
                return Response(
                    {"detail": f"Unable to connect to Razorpay refund service: {exc}"},
                    status=status.HTTP_502_BAD_GATEWAY,
                )

        with transaction.atomic():
            tx.status = PaymentTransaction.Status.REFUNDED
            tx.failure_reason = reason[:255]
            tx.save(update_fields=["status", "failure_reason", "updated_at"])
            tx.order.payment_status = Order.PaymentStatus.REFUNDED
            tx.order.save(update_fields=["payment_status", "updated_at"])
            from platform_ops.services import log_admin_action

            log_admin_action(
                request.user,
                "PAYMENT_REFUNDED",
                "PaymentTransaction",
                tx.id,
                f"Refunded ₹{tx.amount} for order {tx.order.order_number} ({tx.payment_method}). Reason: {reason}",
                metadata={"order_number": tx.order.order_number, "amount": str(tx.amount)},
                request=request,
            )

        return Response(PaymentTransactionSerializer(tx).data)
