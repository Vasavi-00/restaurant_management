from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import DeliveryPartnerProfile
from accounts.permissions import IsAdminRole, IsDeliveryRole
from notifications.models import Notification
from notifications.services import notify_order_status, notify_user
from orders.models import Order, OrderStatusHistory
from payments.models import PaymentTransaction
from .models import (
    DeliveryAssignment,
    DeliverySupportTicket,
    calculate_delivery_earning,
)
from .serializers import (
    AdminApplicationReviewSerializer,
    AdminDeliveryApplicationSerializer,
    AssignmentRespondSerializer,
    AssignmentStageSerializer,
    DeliveryAssignmentSerializer,
    DeliveryPartnerSelfProfileSerializer,
    DeliverySupportTicketSerializer,
    LocationUpdateSerializer,
)


User = get_user_model()


def _expire_stale_assignments(partner=None):
    """Expire any ASSIGNED requests past their response deadline and free the order."""
    now = timezone.now()
    qs = DeliveryAssignment.objects.select_related("order", "delivery_partner").filter(
        status=DeliveryAssignment.Status.ASSIGNED,
        expires_at__lt=now,
    )
    if partner is not None:
        qs = qs.filter(delivery_partner=partner)

    for assignment in qs:
        with transaction.atomic():
            assignment.status = DeliveryAssignment.Status.EXPIRED
            assignment.save(update_fields=["status", "updated_at"])

            order = assignment.order
            if order.delivery_partner_id == assignment.delivery_partner_id and order.status in (
                Order.Status.DELIVERY_ASSIGNED,
                Order.Status.READY_FOR_PICKUP,
            ):
                order.delivery_partner = None
                order.status = Order.Status.READY_FOR_PICKUP
                order.save(update_fields=["delivery_partner", "status", "updated_at"])
                OrderStatusHistory.objects.create(
                    order=order,
                    status=Order.Status.READY_FOR_PICKUP,
                    note=f"Assignment to @{assignment.delivery_partner.username} expired.",
                )
            notify_user(
                assignment.delivery_partner,
                Notification.EventType.DELIVERY_TASK,
                f"Assignment expired ({order.order_number})",
                f"The delivery request for {order.restaurant.name} expired because it was not accepted in time.",
                order=order,
            )


def assign_order_to_partner(order: Order, partner: User, actor: User | None = None) -> DeliveryAssignment:
    """Create a DeliveryAssignment for an approved, active partner and update order state."""
    base_earning, incentive = calculate_delivery_earning(order)
    with transaction.atomic():
        # Mark any open unassigned/stale assignments on this order as REASSIGNED
        DeliveryAssignment.objects.filter(
            order=order,
            status__in=[
                DeliveryAssignment.Status.ASSIGNED,
                DeliveryAssignment.Status.ACCEPTED,
            ],
        ).update(status=DeliveryAssignment.Status.REASSIGNED)

        assignment = DeliveryAssignment.objects.create(
            order=order,
            delivery_partner=partner,
            status=DeliveryAssignment.Status.ASSIGNED,
            delivery_fee_earning=base_earning,
            incentive_amount=incentive,
        )

        order.delivery_partner = partner
        if order.status in (Order.Status.CONFIRMED, Order.Status.PREPARING, Order.Status.READY_FOR_PICKUP):
            if order.status == Order.Status.READY_FOR_PICKUP:
                order.status = Order.Status.DELIVERY_ASSIGNED
        order.save(update_fields=["delivery_partner", "status", "updated_at"])

        OrderStatusHistory.objects.create(
            order=order,
            status=order.status,
            note=f"Delivery partner @{partner.username} assigned.",
            changed_by=actor,
        )
        notify_order_status(order, Order.Status.DELIVERY_ASSIGNED)
        notify_user(
            partner,
            Notification.EventType.DELIVERY_TASK,
            f"New delivery task: {order.order_number}",
            f"Pickup at {order.restaurant.name} ({order.restaurant.area}) • Est. earning ₹{assignment.total_earning}.",
            order=order,
        )
    return assignment


class DeliveryDashboardView(APIView):
    """Summary KPIs, active task, pending requests, and verification state for Delivery Partner."""

    permission_classes = [IsDeliveryRole]

    def get(self, request):
        user = request.user
        profile, _ = DeliveryPartnerProfile.objects.get_or_create(user=user)
        _expire_stale_assignments(partner=user)

        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=today_start.weekday())

        my_assignments = DeliveryAssignment.objects.select_related(
            "order", "order__restaurant"
        ).prefetch_related("order__items").filter(delivery_partner=user)

        delivered_qs = my_assignments.filter(status=DeliveryAssignment.Status.DELIVERED)
        today_delivered = delivered_qs.filter(delivered_at__gte=today_start)
        week_delivered = delivered_qs.filter(delivered_at__gte=week_start)

        today_earnings = today_delivered.aggregate(total=Sum("total_earning"))["total"] or Decimal("0.00")
        weekly_earnings = week_delivered.aggregate(total=Sum("total_earning"))["total"] or Decimal("0.00")

        pending_requests = my_assignments.filter(status=DeliveryAssignment.Status.ASSIGNED)
        active_delivery = my_assignments.filter(
            status__in=DeliveryAssignment.IN_PROGRESS_ACCEPTED_STATUSES
        ).first()

        return Response(
            {
                "profile": DeliveryPartnerSelfProfileSerializer(
                    profile, context={"request": request}
                ).data,
                "stats": {
                    "today_completed_deliveries": today_delivered.count(),
                    "today_earnings": f"{today_earnings:.2f}",
                    "weekly_earnings": f"{weekly_earnings:.2f}",
                    "total_completed_deliveries": delivered_qs.count(),
                    "pending_assignments_count": pending_requests.count(),
                },
                "pending_assignments": DeliveryAssignmentSerializer(
                    pending_requests, many=True
                ).data,
                "active_delivery": (
                    DeliveryAssignmentSerializer(active_delivery).data
                    if active_delivery
                    else None
                ),
            }
        )


class DeliveryFullProfileView(generics.RetrieveUpdateAPIView):
    """Retrieve or update the delivery partner's personal, KYC, vehicle & bank profile."""

    serializer_class = DeliveryPartnerSelfProfileSerializer
    permission_classes = [IsDeliveryRole]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        profile, _ = DeliveryPartnerProfile.objects.get_or_create(user=self.request.user)
        return profile


class DeliveryAvailabilityView(APIView):
    """Safely toggle Online/Offline availability with verification & active-delivery guards."""

    permission_classes = [IsDeliveryRole]

    def post(self, request):
        user = request.user
        profile, _ = DeliveryPartnerProfile.objects.get_or_create(user=user)
        desired_online = bool(request.data.get("is_online"))

        if not user.is_active:
            return Response(
                {"detail": "Your account is deactivated."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if desired_online:
            if profile.verification_status != DeliveryPartnerProfile.VerificationStatus.APPROVED:
                return Response(
                    {
                        "detail": (
                            f"Your account is '{profile.get_verification_status_display()}'. "
                            "You can go online only after Platform Admin approves your documents."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )
        else:
            has_active_delivery = DeliveryAssignment.objects.filter(
                delivery_partner=user,
                status__in=DeliveryAssignment.IN_PROGRESS_ACCEPTED_STATUSES,
            ).exists()
            if has_active_delivery:
                return Response(
                    {
                        "detail": (
                            "You cannot go offline while an active delivery is in progress. "
                            "Complete the delivery or report an issue first."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        profile.is_online = desired_online
        profile.save(update_fields=["is_online", "is_verified", "updated_at"])
        return Response(
            DeliveryPartnerSelfProfileSerializer(profile, context={"request": request}).data
        )


class DeliveryAssignmentListView(generics.ListAPIView):
    """List delivery partner's own assignments filtered by scope, date, and status."""

    serializer_class = DeliveryAssignmentSerializer
    permission_classes = [IsDeliveryRole]

    def get_queryset(self):
        _expire_stale_assignments(partner=self.request.user)
        qs = (
            DeliveryAssignment.objects.select_related("order", "order__restaurant")
            .prefetch_related("order__items")
            .filter(delivery_partner=self.request.user)
        )
        params = self.request.query_params
        scope = params.get("scope")
        status_filter = params.get("status")
        date_from = params.get("date_from")
        date_to = params.get("date_to")

        if scope == "pending":
            qs = qs.filter(status=DeliveryAssignment.Status.ASSIGNED)
        elif scope == "active":
            qs = qs.filter(status__in=DeliveryAssignment.IN_PROGRESS_ACCEPTED_STATUSES)
        elif scope == "history":
            qs = qs.exclude(status__in=DeliveryAssignment.ACTIVE_STATUSES)

        if status_filter:
            qs = qs.filter(status=status_filter.upper())
        if date_from:
            qs = qs.filter(assigned_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(assigned_at__date__lte=date_to)
        return qs


class DeliveryAssignmentRespondView(APIView):
    """Accept or reject a pending delivery assignment safely inside a DB transaction."""

    permission_classes = [IsDeliveryRole]

    def post(self, request, pk):
        user = request.user
        profile, _ = DeliveryPartnerProfile.objects.get_or_create(user=user)
        if profile.verification_status != DeliveryPartnerProfile.VerificationStatus.APPROVED:
            return Response(
                {"detail": "Only approved delivery partners can accept deliveries."},
                status=status.HTTP_403_FORBIDDEN,
            )

        assignment = get_object_or_404(
            DeliveryAssignment.objects.select_related("order", "order__restaurant"),
            pk=pk,
        )
        if assignment.delivery_partner_id != user.id:
            raise PermissionDenied("This assignment does not belong to you.")

        serializer = AssignmentRespondSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        action = serializer.validated_data["action"]
        reason = serializer.validated_data.get("reason", "").strip()

        with transaction.atomic():
            locked = (
                DeliveryAssignment.objects.select_for_update()
                .select_related("order", "order__restaurant")
                .get(pk=assignment.pk)
            )
            if locked.status != DeliveryAssignment.Status.ASSIGNED:
                return Response(
                    {"detail": f"Assignment is already {locked.status}."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if locked.is_expired:
                locked.status = DeliveryAssignment.Status.EXPIRED
                locked.save(update_fields=["status", "updated_at"])
                return Response(
                    {"detail": "This delivery assignment has expired."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            order = locked.order
            if action == "ACCEPT":
                already_claimed = (
                    DeliveryAssignment.objects.filter(
                        order=order,
                        status__in=DeliveryAssignment.IN_PROGRESS_ACCEPTED_STATUSES,
                    )
                    .exclude(pk=locked.pk)
                    .exists()
                )
                if already_claimed:
                    locked.status = DeliveryAssignment.Status.REASSIGNED
                    locked.save(update_fields=["status", "updated_at"])
                    return Response(
                        {"detail": "This order was already accepted by another partner."},
                        status=status.HTTP_409_CONFLICT,
                    )

                locked.status = DeliveryAssignment.Status.ACCEPTED
                locked.accepted_at = timezone.now()
                locked.save(update_fields=["status", "accepted_at", "updated_at"])

                OrderStatusHistory.objects.create(
                    order=order,
                    status=order.status,
                    note=f"Delivery partner @{user.username} accepted the delivery.",
                    changed_by=user,
                )
            else:
                if not reason:
                    return Response(
                        {"detail": "Please provide a reason for rejecting this assignment."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                locked.status = DeliveryAssignment.Status.REJECTED
                locked.rejection_reason = reason
                locked.save(update_fields=["status", "rejection_reason", "updated_at"])

                if order.delivery_partner_id == user.id:
                    order.delivery_partner = None
                    if order.status == Order.Status.DELIVERY_ASSIGNED:
                        order.status = Order.Status.READY_FOR_PICKUP
                    order.save(update_fields=["delivery_partner", "status", "updated_at"])
                    OrderStatusHistory.objects.create(
                        order=order,
                        status=order.status,
                        note=f"Assignment rejected by @{user.username}: {reason}",
                        changed_by=user,
                    )

        locked.refresh_from_db()
        return Response(DeliveryAssignmentSerializer(locked).data)


class DeliveryAssignmentStageView(APIView):
    """Advance an accepted delivery through Arrived -> Picked Up (OTP) -> Out for Delivery -> Delivered (OTP) / Failed."""

    permission_classes = [IsDeliveryRole]

    STAGE_TRANSITIONS = {
        DeliveryAssignment.Status.ACCEPTED: {
            DeliveryAssignment.Status.ARRIVED_AT_RESTAURANT,
            DeliveryAssignment.Status.PICKED_UP,
            DeliveryAssignment.Status.FAILED,
        },
        DeliveryAssignment.Status.ARRIVED_AT_RESTAURANT: {
            DeliveryAssignment.Status.PICKED_UP,
            DeliveryAssignment.Status.FAILED,
        },
        DeliveryAssignment.Status.PICKED_UP: {
            DeliveryAssignment.Status.OUT_FOR_DELIVERY,
            DeliveryAssignment.Status.DELIVERED,
            DeliveryAssignment.Status.FAILED,
        },
        DeliveryAssignment.Status.OUT_FOR_DELIVERY: {
            DeliveryAssignment.Status.DELIVERED,
            DeliveryAssignment.Status.FAILED,
        },
    }

    def post(self, request, pk):
        assignment = get_object_or_404(
            DeliveryAssignment.objects.select_related("order", "order__restaurant", "order__customer"),
            pk=pk,
        )
        if assignment.delivery_partner_id != request.user.id:
            raise PermissionDenied("You cannot update another partner's delivery.")

        serializer = AssignmentStageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target_stage = serializer.validated_data["stage"]
        otp = serializer.validated_data.get("otp", "").strip()
        reason = serializer.validated_data.get("reason", "").strip()
        notes = serializer.validated_data.get("notes", "").strip()

        allowed_next = self.STAGE_TRANSITIONS.get(assignment.status, set())
        if target_stage not in allowed_next:
            return Response(
                {
                    "detail": (
                        f"Cannot transition delivery from {assignment.status} to {target_stage}."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()
        order = assignment.order

        if target_stage == DeliveryAssignment.Status.PICKED_UP:
            if not otp or otp != assignment.pickup_otp:
                return Response(
                    {"detail": "Invalid restaurant pickup OTP. Please verify the 4-digit code with the restaurant."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if target_stage == DeliveryAssignment.Status.DELIVERED:
            if not otp or otp != assignment.delivery_otp:
                return Response(
                    {"detail": "Invalid customer delivery OTP. Please ask the customer for their 4-digit delivery code."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if target_stage == DeliveryAssignment.Status.FAILED and len(reason) < 4:
            return Response(
                {"detail": "Please enter a clear reason before marking a delivery as failed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            assignment.status = target_stage
            if notes:
                assignment.notes = notes

            if target_stage == DeliveryAssignment.Status.ARRIVED_AT_RESTAURANT:
                assignment.arrived_at = now
                OrderStatusHistory.objects.create(
                    order=order,
                    status=order.status,
                    note=f"Delivery partner @{request.user.username} arrived at {order.restaurant.name}.",
                    changed_by=request.user,
                )

            elif target_stage == DeliveryAssignment.Status.PICKED_UP:
                assignment.picked_up_at = now
                order.status = Order.Status.PICKED_UP
                order.save(update_fields=["status", "updated_at"])
                OrderStatusHistory.objects.create(
                    order=order,
                    status=Order.Status.PICKED_UP,
                    note=f"Order picked up by @{request.user.username} (OTP verified).",
                    changed_by=request.user,
                )
                notify_order_status(order, Order.Status.PICKED_UP)

            elif target_stage == DeliveryAssignment.Status.OUT_FOR_DELIVERY:
                order.status = Order.Status.OUT_FOR_DELIVERY
                order.save(update_fields=["status", "updated_at"])
                OrderStatusHistory.objects.create(
                    order=order,
                    status=Order.Status.OUT_FOR_DELIVERY,
                    note="Partner is en route to customer.",
                    changed_by=request.user,
                )
                notify_order_status(order, Order.Status.OUT_FOR_DELIVERY)

            elif target_stage == DeliveryAssignment.Status.DELIVERED:
                assignment.delivered_at = now
                order.status = Order.Status.DELIVERED
                if (
                    order.payment_method == Order.PaymentMethod.COD
                    and order.payment_status == Order.PaymentStatus.PENDING
                ):
                    order.payment_status = Order.PaymentStatus.PAID
                    PaymentTransaction.objects.filter(
                        order=order, payment_method=Order.PaymentMethod.COD
                    ).update(status=PaymentTransaction.Status.PAID, paid_at=now)
                order.save(update_fields=["status", "payment_status", "updated_at"])
                OrderStatusHistory.objects.create(
                    order=order,
                    status=Order.Status.DELIVERED,
                    note=f"Delivered by @{request.user.username} (Customer OTP verified).",
                    changed_by=request.user,
                )
                notify_order_status(order, Order.Status.DELIVERED)
                if order.restaurant.owner_id:
                    notify_user(
                        order.restaurant.owner,
                        Notification.EventType.ORDER_DELIVERED,
                        f"Order {order.order_number} delivered",
                        f"Your order {order.order_number} was delivered to the customer.",
                        order=order,
                    )
                notify_user(
                    request.user,
                    Notification.EventType.DELIVERY_EARNINGS,
                    f"Earned ₹{assignment.total_earning} ({order.order_number})",
                    f"Completed delivery for {order.restaurant.name}. Added ₹{assignment.total_earning} to pending settlement.",
                    order=order,
                )

            elif target_stage == DeliveryAssignment.Status.FAILED:
                assignment.failure_reason = reason
                order.status = Order.Status.FAILED
                order.save(update_fields=["status", "updated_at"])
                OrderStatusHistory.objects.create(
                    order=order,
                    status=Order.Status.FAILED,
                    note=f"Delivery failed: {reason}",
                    changed_by=request.user,
                )
                DeliverySupportTicket.objects.create(
                    delivery_partner=request.user,
                    assignment=assignment,
                    category=DeliverySupportTicket.Category.CUSTOMER_UNAVAILABLE,
                    subject=f"Delivery Failed: {order.order_number}",
                    description=reason,
                )
                notify_order_status(order, Order.Status.FAILED)

            assignment.save()

            # Stop active location sharing when delivery ends
            if target_stage in (
                DeliveryAssignment.Status.DELIVERED,
                DeliveryAssignment.Status.FAILED,
            ):
                DeliveryPartnerProfile.objects.filter(user=request.user).update(
                    last_latitude=None,
                    last_longitude=None,
                    last_location_at=None,
                )

        return Response(DeliveryAssignmentSerializer(assignment).data)


class DeliveryLocationUpdateView(APIView):
    """Accept real browser GPS coordinates only while partner is on an active delivery."""

    permission_classes = [IsDeliveryRole]

    def post(self, request, pk):
        assignment = get_object_or_404(DeliveryAssignment, pk=pk)
        if assignment.delivery_partner_id != request.user.id:
            raise PermissionDenied("Not your assignment.")
        if assignment.status not in DeliveryAssignment.IN_PROGRESS_ACCEPTED_STATUSES:
            return Response(
                {"detail": "Location sharing is allowed only during an active delivery."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = LocationUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        profile, _ = DeliveryPartnerProfile.objects.get_or_create(user=request.user)
        profile.last_latitude = serializer.validated_data["latitude"]
        profile.last_longitude = serializer.validated_data["longitude"]
        profile.last_location_at = timezone.now()
        profile.save(update_fields=["last_latitude", "last_longitude", "last_location_at", "updated_at"])

        return Response(
            {
                "latitude": str(profile.last_latitude),
                "longitude": str(profile.last_longitude),
                "last_location_at": profile.last_location_at,
            }
        )


class DeliveryEarningsView(APIView):
    """Backend-calculated earnings breakdown (today, week, month, pending vs settled)."""

    permission_classes = [IsDeliveryRole]

    def get(self, request):
        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=today_start.weekday())
        month_start = today_start.replace(day=1)

        delivered = (
            DeliveryAssignment.objects.select_related("order", "order__restaurant")
            .filter(
                delivery_partner=request.user,
                status=DeliveryAssignment.Status.DELIVERED,
            )
            .order_by("-delivered_at")
        )

        def _sum_earnings(qs):
            val = qs.aggregate(total=Sum("total_earning"))["total"]
            return f"{(val or Decimal('0.00')):.2f}"

        pending_qs = delivered.filter(settlement_status=DeliveryAssignment.SettlementStatus.PENDING)
        settled_qs = delivered.filter(settlement_status=DeliveryAssignment.SettlementStatus.SETTLED)

        return Response(
            {
                "summary": {
                    "today_earnings": _sum_earnings(delivered.filter(delivered_at__gte=today_start)),
                    "weekly_earnings": _sum_earnings(delivered.filter(delivered_at__gte=week_start)),
                    "monthly_earnings": _sum_earnings(delivered.filter(delivered_at__gte=month_start)),
                    "total_earnings": _sum_earnings(delivered),
                    "pending_amount": _sum_earnings(pending_qs),
                    "settled_amount": _sum_earnings(settled_qs),
                    "completed_deliveries_count": delivered.count(),
                },
                "formula_description": (
                    "Base fee = max(order delivery fee, ₹30.00) + ₹15.00 high-value order incentive (orders ≥ ₹500) - deductions."
                ),
                "transactions": DeliveryAssignmentSerializer(delivered, many=True).data,
            }
        )


class DeliverySupportTicketListCreateView(generics.ListCreateAPIView):
    """List or create support tickets for the logged-in delivery partner."""

    serializer_class = DeliverySupportTicketSerializer
    permission_classes = [IsDeliveryRole]

    def get_queryset(self):
        return DeliverySupportTicket.objects.select_related(
            "delivery_partner", "assignment", "assignment__order"
        ).filter(delivery_partner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(delivery_partner=self.request.user)


class AdminDeliveryApplicationsView(generics.ListAPIView):
    """Platform Admin list of all Delivery Partner applications & KYC documents."""

    serializer_class = AdminDeliveryApplicationSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        qs = DeliveryPartnerProfile.objects.select_related("user").order_by("-created_at")
        v_status = self.request.query_params.get("verification_status")
        if v_status:
            qs = qs.filter(verification_status=v_status.upper())
        return qs


class AdminReviewDeliveryApplicationView(APIView):
    """Platform Admin endpoint to Approve, Reject, Request Docs, or Suspend a Delivery Partner."""

    permission_classes = [IsAdminRole]

    def post(self, request, user_id):
        profile = get_object_or_404(
            DeliveryPartnerProfile.objects.select_related("user"),
            user_id=user_id,
        )
        serializer = AdminApplicationReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        v_status = serializer.validated_data["verification_status"]
        notes = serializer.validated_data.get("verification_notes", "").strip()
        is_active = serializer.validated_data.get("is_active")

        if v_status in (
            DeliveryPartnerProfile.VerificationStatus.REJECTED,
            DeliveryPartnerProfile.VerificationStatus.DOCS_REQUESTED,
        ) and not notes:
            return Response(
                {"detail": "Please provide review notes explaining the rejection or document request."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            if is_active is not None:
                profile.user.is_active = is_active
                profile.user.save(update_fields=["is_active"])
            elif v_status == DeliveryPartnerProfile.VerificationStatus.SUSPENDED:
                profile.user.is_active = False
                profile.user.save(update_fields=["is_active"])
            elif v_status == DeliveryPartnerProfile.VerificationStatus.APPROVED:
                profile.user.is_active = True
                profile.user.save(update_fields=["is_active"])

            profile.verification_status = v_status
            profile.verification_notes = notes
            profile.save()

            notify_user(
                profile.user,
                Notification.EventType.DELIVERY_VERIFICATION,
                f"Application status: {profile.get_verification_status_display()}",
                notes
                or (
                    "Congratulations! Your delivery partner documents are approved. You can now go online and accept deliveries."
                    if v_status == DeliveryPartnerProfile.VerificationStatus.APPROVED
                    else f"Your verification status was updated to {profile.get_verification_status_display()}."
                ),
            )
            from platform_ops.services import log_admin_action

            log_admin_action(
                request.user,
                f"DELIVERY_PARTNER_{v_status}",
                "DeliveryPartnerProfile",
                profile.user_id,
                f"Reviewed @{profile.user.username} -> {v_status}. {notes}".strip(),
                metadata={"status": v_status, "notes": notes},
                request=request,
            )

        return Response(
            AdminDeliveryApplicationSerializer(profile, context={"request": request}).data
        )


class AdminSettleDeliveryEarningView(APIView):
    """Platform Admin endpoint to mark a delivered assignment's earning as settled."""

    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        assignment = get_object_or_404(
            DeliveryAssignment.objects.select_related("order", "delivery_partner"),
            pk=pk,
            status=DeliveryAssignment.Status.DELIVERED,
        )
        assignment.settlement_status = DeliveryAssignment.SettlementStatus.SETTLED
        assignment.settled_at = timezone.now()
        assignment.save(update_fields=["settlement_status", "settled_at", "updated_at"])

        notify_user(
            assignment.delivery_partner,
            Notification.EventType.DELIVERY_EARNINGS,
            f"Payout settled for {assignment.order.order_number}",
            f"₹{assignment.total_earning} has been marked as settled to your registered bank account.",
            order=assignment.order,
        )
        from platform_ops.services import log_admin_action

        log_admin_action(
            request.user,
            "DELIVERY_PAYOUT_SETTLED",
            "DeliveryAssignment",
            assignment.id,
            f"Settled ₹{assignment.total_earning} to @{assignment.delivery_partner.username} for {assignment.order.order_number}.",
            request=request,
        )
        return Response(DeliveryAssignmentSerializer(assignment).data)


class AdminDeliveryAssignmentListView(generics.ListAPIView):
    """Platform Admin monitor of all delivery assignments (pending, active, delivered, failed)."""

    serializer_class = DeliveryAssignmentSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        qs = DeliveryAssignment.objects.select_related(
            "order", "order__restaurant", "order__customer", "delivery_partner"
        ).order_by("-assigned_at")
        a_status = (self.request.query_params.get("status") or "").strip()
        partner_id = (self.request.query_params.get("partner") or "").strip()
        settlement = (self.request.query_params.get("settlement_status") or "").strip()
        if a_status:
            qs = qs.filter(status=a_status.upper())
        if partner_id and partner_id.isdigit():
            qs = qs.filter(delivery_partner_id=int(partner_id))
        if settlement:
            qs = qs.filter(settlement_status=settlement.upper())
        return qs


class AdminAutoDispatchOrderView(APIView):
    """Find an eligible online, approved delivery partner in the restaurant's city and assign."""

    permission_classes = [IsAdminRole]

    def post(self, request, order_number):
        order = get_object_or_404(Order.objects.select_related("restaurant"), order_number=order_number)
        if order.status not in (
            Order.Status.CONFIRMED,
            Order.Status.PREPARING,
            Order.Status.READY_FOR_PICKUP,
        ):
            return Response(
                {"detail": "Order is not in a dispatchable stage."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        eligible_profiles = DeliveryPartnerProfile.objects.select_related("user").filter(
            user__role=User.Role.DELIVERY,
            user__is_active=True,
            is_verified=True,
            is_online=True,
        )
        # Prefer partner in the same city if specified, otherwise any online verified partner
        city_match = eligible_profiles.filter(city__iexact=order.restaurant.city).first()
        chosen_profile = city_match or eligible_profiles.first()
        if chosen_profile is None:
            return Response(
                {"detail": "No online, verified delivery partners are currently available."},
                status=status.HTTP_404_NOT_FOUND,
            )

        assignment = assign_order_to_partner(order, chosen_profile.user, actor=request.user)
        return Response(DeliveryAssignmentSerializer(assignment).data, status=status.HTTP_201_CREATED)
