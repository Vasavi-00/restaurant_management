from decimal import Decimal
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole
from accounts.serializers import AdminUserUpdateSerializer
from notifications.models import Notification
from notifications.services import notify_user
from orders.models import Order
from orders.serializers import OrderSerializer
from products.models import Product
from products.serializers import ProductPublicSerializer
from restaurants.models import Restaurant
from restaurants.serializers import RestaurantAdminSerializer
from reviews.models import Review
from .models import (
    AuditLog,
    CommissionHistory,
    PlatformSettingHistory,
    PlatformSettings,
    RestaurantSettlement,
    SettlementOrder,
    SupportTicket,
)
from .serializers import (
    AdminPlatformSettingsSerializer,
    AdminSupportTicketUpdateSerializer,
    AuditLogSerializer,
    CommissionHistorySerializer,
    PlatformSettingHistorySerializer,
    PublicPlatformSettingsSerializer,
    RestaurantSettlementSerializer,
    SupportTicketCreateSerializer,
    SupportTicketSerializer,
)
from .services import log_admin_action

User = get_user_model()


class PublicPlatformSettingsView(APIView):
    """Publicly readable non-sensitive platform rules, branding, and policies."""

    permission_classes = [AllowAny]

    def get(self, request):
        settings_obj = PlatformSettings.get_solo()
        return Response(
            PublicPlatformSettingsSerializer(settings_obj, context={"request": request}).data
        )


class AdminPlatformSettingsView(APIView):
    """Admin endpoint to inspect or update global marketplace configuration."""

    permission_classes = [IsAdminRole]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        settings_obj = PlatformSettings.get_solo()
        return Response(
            AdminPlatformSettingsSerializer(settings_obj, context={"request": request}).data
        )

    def patch(self, request):
        settings_obj = PlatformSettings.get_solo()
        tracked_fields = [
            "platform_name",
            "support_email",
            "support_phone",
            "default_commission_percentage",
            "base_delivery_fee",
            "free_delivery_min_order",
            "gst_percentage",
            "platform_fee",
            "cancellation_window_minutes",
            "allow_cod",
            "allow_online_payment",
            "delivery_assignment_timeout_minutes",
        ]
        before = {f: str(getattr(settings_obj, f)) for f in tracked_fields}

        serializer = AdminPlatformSettingsSerializer(
            settings_obj, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        updated = serializer.save(updated_by=request.user)

        changes = {}
        for f in tracked_fields:
            new_val = str(getattr(updated, f))
            if before[f] != new_val:
                changes[f] = {"from": before[f], "to": new_val}

        if changes:
            PlatformSettingHistory.objects.create(changed_by=request.user, changes=changes)
            log_admin_action(
                request.user,
                "SETTINGS_UPDATED",
                "PlatformSettings",
                updated.pk,
                f"Updated platform settings: {', '.join(changes.keys())}",
                metadata=changes,
                request=request,
            )

        return Response(
            AdminPlatformSettingsSerializer(updated, context={"request": request}).data
        )


class AdminPlatformSettingHistoryView(generics.ListAPIView):
    """Audit trail of changes made to PlatformSettings."""

    serializer_class = PlatformSettingHistorySerializer
    permission_classes = [IsAdminRole]
    queryset = PlatformSettingHistory.objects.select_related("changed_by").all()


class AdminAuditLogListView(generics.ListAPIView):
    """Immutable log of sensitive administrative actions."""

    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        qs = AuditLog.objects.select_related("actor").all()
        action = (self.request.query_params.get("action") or "").strip()
        target_type = (self.request.query_params.get("target_type") or "").strip()
        search = (self.request.query_params.get("search") or "").strip()
        if action:
            qs = qs.filter(action__iexact=action)
        if target_type:
            qs = qs.filter(target_type__iexact=target_type)
        if search:
            qs = qs.filter(
                Q(description__icontains=search)
                | Q(target_id__icontains=search)
                | Q(actor__username__icontains=search)
            )
        return qs


class SupportTicketListCreateView(APIView):
    """Allow Customers, Restaurant Partners, and Delivery Partners to file and view their own tickets."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        tickets = (
            SupportTicket.objects.select_related(
                "reporter", "related_order", "related_restaurant", "assigned_to"
            )
            .filter(reporter=request.user)
        )
        return Response(SupportTicketSerializer(tickets, many=True).data)

    def post(self, request):
        serializer = SupportTicketCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        order = None
        restaurant = None
        order_number = (data.get("order_number") or "").strip()
        if order_number:
            order = Order.objects.select_related("restaurant").filter(
                order_number__iexact=order_number
            ).first()
            if order is None:
                return Response(
                    {"order_number": "Order number not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            is_owner = (
                order.customer_id == request.user.id
                or order.restaurant.owner_id == request.user.id
                or order.delivery_partner_id == request.user.id
            )
            if not is_owner and request.user.role != User.Role.ADMIN and not request.user.is_superuser:
                return Response(
                    {"order_number": "You can only link orders belonging to your account."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            restaurant = order.restaurant

        ticket = SupportTicket.objects.create(
            reporter=request.user,
            reporter_role=request.user.role,
            related_order=order,
            related_restaurant=restaurant,
            category=data["category"],
            priority=data["priority"],
            subject=data["subject"].strip(),
            description=data["description"].strip(),
        )
        return Response(SupportTicketSerializer(ticket).data, status=status.HTTP_201_CREATED)


class AdminSupportTicketListView(generics.ListAPIView):
    """Admin centralized support & complaints queue across all portal roles."""

    serializer_class = SupportTicketSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        qs = SupportTicket.objects.select_related(
            "reporter", "related_order", "related_restaurant", "assigned_to"
        ).all()
        t_status = (self.request.query_params.get("status") or "").strip()
        role = (self.request.query_params.get("role") or "").strip()
        category = (self.request.query_params.get("category") or "").strip()
        search = (self.request.query_params.get("search") or "").strip()

        if t_status:
            qs = qs.filter(status=t_status.upper())
        if role:
            qs = qs.filter(reporter_role=role.upper())
        if category:
            qs = qs.filter(category=category.upper())
        if search:
            qs = qs.filter(
                Q(ticket_number__icontains=search)
                | Q(subject__icontains=search)
                | Q(description__icontains=search)
                | Q(reporter__username__icontains=search)
            )
        return qs


class AdminSupportTicketUpdateView(APIView):
    """Admin endpoint to assign tickets, update status, record internal notes & resolutions."""

    permission_classes = [IsAdminRole]

    def patch(self, request, pk):
        ticket = get_object_or_404(
            SupportTicket.objects.select_related("reporter", "related_order"),
            pk=pk,
        )
        serializer = AdminSupportTicketUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if "status" in data:
            ticket.status = data["status"]
            if data["status"] in (SupportTicket.Status.RESOLVED, SupportTicket.Status.CLOSED):
                ticket.resolved_at = timezone.now()
        if "priority" in data:
            ticket.priority = data["priority"]
        if "assigned_to" in data:
            ticket.assigned_to = data["assigned_to"]
        if "internal_notes" in data:
            ticket.internal_notes = data["internal_notes"]
        if "resolution_note" in data:
            ticket.resolution_note = data["resolution_note"]

        ticket.save()
        notify_user(
            ticket.reporter,
            Notification.EventType.SUPPORT_UPDATE,
            f"Ticket {ticket.ticket_number}: {ticket.get_status_display()}",
            ticket.resolution_note
            or f"Your support ticket '{ticket.subject}' is now {ticket.get_status_display()}.",
            order=ticket.related_order,
        )
        log_admin_action(
            request.user,
            "SUPPORT_TICKET_UPDATED",
            "SupportTicket",
            ticket.ticket_number,
            f"Updated ticket {ticket.ticket_number} to {ticket.status}",
            metadata={"status": ticket.status, "priority": ticket.priority},
            request=request,
        )
        return Response(SupportTicketSerializer(ticket).data)


class AdminCommissionOverviewView(APIView):
    """Return platform default commission, per-restaurant balances, history, and settlements."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        settings_obj = PlatformSettings.get_solo()
        restaurants = Restaurant.objects.select_related("owner").order_by("name")

        unsettled_delivered = (
            Order.objects.filter(
                status=Order.Status.DELIVERED,
                settlement_link__isnull=True,
            )
            .select_related("restaurant")
        )
        balance_map = {}
        for order in unsettled_delivered:
            entry = balance_map.setdefault(
                order.restaurant_id,
                {
                    "unsettled_orders_count": 0,
                    "gross_sales": Decimal("0.00"),
                    "commission_amount": Decimal("0.00"),
                    "net_payable": Decimal("0.00"),
                },
            )
            entry["unsettled_orders_count"] += 1
            entry["gross_sales"] += order.subtotal
            entry["commission_amount"] += order.effective_commission_amount
            entry["net_payable"] += order.effective_restaurant_earning

        restaurant_rows = []
        for r in restaurants:
            bal = balance_map.get(
                r.id,
                {
                    "unsettled_orders_count": 0,
                    "gross_sales": Decimal("0.00"),
                    "commission_amount": Decimal("0.00"),
                    "net_payable": Decimal("0.00"),
                },
            )
            restaurant_rows.append(
                {
                    "id": r.id,
                    "name": r.name,
                    "city": r.city,
                    "approval_status": r.approval_status,
                    "commission_percentage": f"{r.commission_percentage:.2f}",
                    "unsettled_orders_count": bal["unsettled_orders_count"],
                    "unsettled_gross_sales": f"{bal['gross_sales']:.2f}",
                    "unsettled_commission": f"{bal['commission_amount']:.2f}",
                    "unsettled_net_payable": f"{bal['net_payable']:.2f}",
                }
            )

        history = CommissionHistory.objects.select_related("restaurant", "changed_by")[:30]
        settlements = RestaurantSettlement.objects.select_related("restaurant", "settled_by")[:30]

        return Response(
            {
                "default_commission_percentage": f"{settings_obj.default_commission_percentage:.2f}",
                "restaurants": restaurant_rows,
                "commission_history": CommissionHistorySerializer(history, many=True).data,
                "settlements": RestaurantSettlementSerializer(settlements, many=True).data,
            }
        )


class AdminRestaurantCommissionUpdateView(APIView):
    """Update a restaurant's commission rate with mandatory CommissionHistory + AuditLog."""

    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        restaurant = get_object_or_404(Restaurant, pk=pk)
        raw_rate = request.data.get("commission_percentage")
        reason = str(request.data.get("reason") or "").strip()
        try:
            new_rate = Decimal(str(raw_rate))
        except Exception:
            return Response(
                {"detail": "Provide a valid decimal commission_percentage between 0 and 50."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if new_rate < Decimal("0.00") or new_rate > Decimal("50.00"):
            return Response(
                {"detail": "Commission percentage must be between 0.00 and 50.00."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        old_rate = restaurant.commission_percentage
        with transaction.atomic():
            restaurant.commission_percentage = new_rate
            restaurant.save(update_fields=["commission_percentage", "updated_at"])
            CommissionHistory.objects.create(
                restaurant=restaurant,
                previous_rate=old_rate,
                new_rate=new_rate,
                reason=reason,
                changed_by=request.user,
            )
            log_admin_action(
                request.user,
                "COMMISSION_UPDATED",
                "Restaurant",
                restaurant.id,
                f"Changed commission for {restaurant.name} from {old_rate}% to {new_rate}%",
                metadata={"previous_rate": str(old_rate), "new_rate": str(new_rate), "reason": reason},
                request=request,
            )

        return Response(RestaurantAdminSerializer(restaurant, context={"request": request}).data)


class AdminRestaurantSettlementCreateView(APIView):
    """Create and optionally immediately settle all eligible unsettled delivered orders for a restaurant."""

    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        restaurant = get_object_or_404(Restaurant.objects.select_related("owner"), pk=pk)
        payout_notes = str(request.data.get("payout_notes") or "").strip()
        mark_settled = bool(request.data.get("mark_settled", True))

        with transaction.atomic():
            eligible_orders = list(
                Order.objects.select_for_update()
                .filter(
                    restaurant=restaurant,
                    status=Order.Status.DELIVERED,
                    settlement_link__isnull=True,
                )
            )
            if not eligible_orders:
                return Response(
                    {"detail": "No unsettled delivered orders found for this restaurant."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            gross_sales = sum((o.subtotal for o in eligible_orders), Decimal("0.00"))
            commission_total = sum(
                (o.effective_commission_amount for o in eligible_orders), Decimal("0.00")
            )
            net_payable = sum(
                (o.effective_restaurant_earning for o in eligible_orders), Decimal("0.00")
            )

            settlement = RestaurantSettlement.objects.create(
                restaurant=restaurant,
                orders_count=len(eligible_orders),
                gross_sales=gross_sales,
                commission_deducted=commission_total,
                net_payable=net_payable,
                status=(
                    RestaurantSettlement.Status.SETTLED
                    if mark_settled
                    else RestaurantSettlement.Status.PENDING
                ),
                payout_notes=payout_notes,
                settled_by=request.user if mark_settled else None,
                settled_at=timezone.now() if mark_settled else None,
            )
            SettlementOrder.objects.bulk_create(
                [SettlementOrder(order=o, settlement=settlement) for o in eligible_orders]
            )
            log_admin_action(
                request.user,
                "RESTAURANT_SETTLEMENT_CREATED",
                "RestaurantSettlement",
                settlement.settlement_reference,
                f"Created settlement {settlement.settlement_reference} for {restaurant.name}: ₹{net_payable}",
                metadata={"orders_count": len(eligible_orders), "status": settlement.status},
                request=request,
            )
            if restaurant.owner:
                notify_user(
                    restaurant.owner,
                    Notification.EventType.RESTAURANT_STATUS,
                    f"Settlement {settlement.settlement_reference} processed",
                    f"Net payout of ₹{net_payable} covering {len(eligible_orders)} delivered order(s) is {settlement.get_status_display()}.",
                )

        return Response(RestaurantSettlementSerializer(settlement).data, status=status.HTTP_201_CREATED)


class AdminRestaurantSettlementMarkSettledView(APIView):
    """Mark an existing pending restaurant settlement as settled."""

    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        with transaction.atomic():
            settlement = get_object_or_404(
                RestaurantSettlement.objects.select_for_update().select_related("restaurant"),
                pk=pk,
            )
            if settlement.status == RestaurantSettlement.Status.SETTLED:
                return Response(
                    {"detail": "This settlement has already been marked as settled."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            settlement.status = RestaurantSettlement.Status.SETTLED
            settlement.settled_by = request.user
            settlement.settled_at = timezone.now()
            notes = str(request.data.get("payout_notes") or "").strip()
            if notes:
                settlement.payout_notes = notes
            settlement.save()
            log_admin_action(
                request.user,
                "RESTAURANT_SETTLEMENT_SETTLED",
                "RestaurantSettlement",
                settlement.settlement_reference,
                f"Marked settlement {settlement.settlement_reference} as settled.",
                request=request,
            )
        return Response(RestaurantSettlementSerializer(settlement).data)


class AdminCustomerDetailView(APIView):
    """Inspect a customer's safe profile, order history, and complaints."""

    permission_classes = [IsAdminRole]

    def get(self, request, pk):
        customer = get_object_or_404(User, pk=pk, role=User.Role.CUSTOMER)
        orders = (
            Order.objects.select_related("restaurant")
            .prefetch_related("items", "status_history")
            .filter(customer=customer)[:30]
        )
        tickets = SupportTicket.objects.filter(reporter=customer)[:20]
        return Response(
            {
                "customer": AdminUserUpdateSerializer(customer).data,
                "orders": OrderSerializer(orders, many=True).data,
                "tickets": SupportTicketSerializer(tickets, many=True).data,
                "reviews_count": Review.objects.filter(customer=customer).count(),
            }
        )


class AdminRestaurantDetailInsightsView(APIView):
    """Inspect full owner info, KYC docs, menu items, recent orders, commission history & settlements."""

    permission_classes = [IsAdminRole]

    def get(self, request, pk):
        restaurant = get_object_or_404(Restaurant.objects.select_related("owner"), pk=pk)
        products = Product.objects.select_related("category").filter(restaurant=restaurant)
        orders = (
            Order.objects.select_related("customer", "delivery_partner")
            .prefetch_related("items", "status_history")
            .filter(restaurant=restaurant)[:25]
        )
        commission_history = CommissionHistory.objects.select_related("changed_by").filter(
            restaurant=restaurant
        )[:15]
        settlements = RestaurantSettlement.objects.select_related("settled_by").filter(
            restaurant=restaurant
        )[:15]

        return Response(
            {
                "restaurant": RestaurantAdminSerializer(
                    restaurant, context={"request": request}
                ).data,
                "products": ProductPublicSerializer(
                    products, many=True, context={"request": request}
                ).data,
                "orders": OrderSerializer(orders, many=True).data,
                "commission_history": CommissionHistorySerializer(
                    commission_history, many=True
                ).data,
                "settlements": RestaurantSettlementSerializer(settlements, many=True).data,
            }
        )
