import csv
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate, TruncMonth
from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import DeliveryPartnerProfile
from accounts.permissions import IsAdminRole, IsRestaurantPartnerRole
from coupons.models import Coupon
from delivery.models import DeliveryAssignment
from orders.models import Order, OrderItem
from orders.serializers import OrderSerializer
from payments.models import PaymentTransaction
from platform_ops.models import SupportTicket
from products.models import Product
from restaurants.models import Restaurant


User = get_user_model()


def _decimal_str(val) -> str:
    return f"{(val or Decimal('0.00')):.2f}"


def _filter_orders_by_dates(qs, request):
    start = parse_date((request.query_params.get("start_date") or "").strip())
    end = parse_date((request.query_params.get("end_date") or "").strip())
    if start:
        qs = qs.filter(created_at__date__gte=start)
    if end:
        qs = qs.filter(created_at__date__lte=end)
    return qs


class AdminReportsOverviewView(APIView):
    """Platform-wide sales, orders, commission, settlement, partner & CSV-ready analytics."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        period = (request.query_params.get("period") or "weekly").strip().lower()

        all_orders = _filter_orders_by_dates(
            Order.objects.select_related("restaurant", "customer").all(), request
        )
        today_orders = all_orders.filter(created_at__gte=today_start)

        excluded_sales_statuses = [
            Order.Status.CANCELLED,
            Order.Status.REJECTED,
            Order.Status.FAILED,
        ]
        valid_sales_orders = all_orders.exclude(status__in=excluded_sales_statuses)
        today_sales_orders = today_orders.exclude(status__in=excluded_sales_statuses)

        total_sales = valid_sales_orders.aggregate(total=Sum("final_total"))["total"] or Decimal("0.00")
        today_sales = today_sales_orders.aggregate(total=Sum("final_total"))["total"] or Decimal("0.00")

        commission_total = sum(
            (o.effective_commission_amount for o in valid_sales_orders), Decimal("0.00")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        unsettled_delivered = Order.objects.filter(
            status=Order.Status.DELIVERED,
            settlement_link__isnull=True,
        ).select_related("restaurant")
        pending_restaurant_settlements = sum(
            (o.effective_restaurant_earning for o in unsettled_delivered), Decimal("0.00")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        pending_delivery_settlements = (
            DeliveryAssignment.objects.filter(
                status=DeliveryAssignment.Status.DELIVERED,
                settlement_status=DeliveryAssignment.SettlementStatus.PENDING,
            ).aggregate(total=Sum("total_earning"))["total"]
            or Decimal("0.00")
        )

        pending_statuses = [
            Order.Status.PENDING,
            Order.Status.CONFIRMED,
            Order.Status.PREPARING,
            Order.Status.READY_FOR_PICKUP,
            Order.Status.DELIVERY_ASSIGNED,
            Order.Status.PICKED_UP,
            Order.Status.OUT_FOR_DELIVERY,
        ]

        best_selling = (
            OrderItem.objects.filter(order__in=valid_sales_orders, order__status=Order.Status.DELIVERED)
            .values("product_id", "product_name_snapshot", "order__restaurant__name")
            .annotate(
                total_quantity=Sum("quantity"),
                total_revenue=Sum("item_subtotal"),
            )
            .order_by("-total_quantity")[:8]
        )

        if period == "daily":
            days = 1
        elif period == "monthly":
            days = 30
        else:
            days = 7

        range_start = today_start - timedelta(days=days - 1)
        if period == "monthly":
            trend_rows = (
                valid_sales_orders.filter(created_at__gte=today_start - timedelta(days=180))
                .annotate(bucket=TruncMonth("created_at"))
                .values("bucket")
                .annotate(orders_count=Count("id"), revenue=Sum("final_total"))
                .order_by("bucket")
            )
            sales_trend = [
                {
                    "date": str(row["bucket"].date())[:7],
                    "orders": row["orders_count"],
                    "revenue": _decimal_str(row["revenue"]),
                }
                for row in trend_rows
            ]
        else:
            trend_rows = (
                valid_sales_orders.filter(created_at__gte=range_start)
                .annotate(day=TruncDate("created_at"))
                .values("day")
                .annotate(orders_count=Count("id"), revenue=Sum("final_total"))
                .order_by("day")
            )
            trend_map = {
                str(row["day"]): {
                    "date": str(row["day"]),
                    "orders": row["orders_count"],
                    "revenue": _decimal_str(row["revenue"]),
                }
                for row in trend_rows
            }
            sales_trend = []
            for offset in range(days):
                day_str = str((range_start + timedelta(days=offset)).date())
                sales_trend.append(
                    trend_map.get(day_str, {"date": day_str, "orders": 0, "revenue": "0.00"})
                )

        restaurant_perf = (
            valid_sales_orders.values("restaurant_id", "restaurant__name", "restaurant__city")
            .annotate(orders_count=Count("id"), gross_revenue=Sum("subtotal"))
            .order_by("-gross_revenue")[:8]
        )

        delivery_perf = (
            DeliveryAssignment.objects.filter(status=DeliveryAssignment.Status.DELIVERED)
            .values("delivery_partner_id", "delivery_partner__username")
            .annotate(completed_count=Count("id"), total_earnings=Sum("total_earning"))
            .order_by("-completed_count")[:8]
        )

        coupon_perf = Coupon.objects.order_by("-used_count")[:8]

        payment_summary = {
            "paid_total": _decimal_str(
                PaymentTransaction.objects.filter(status=PaymentTransaction.Status.PAID).aggregate(
                    total=Sum("amount")
                )["total"]
            ),
            "refunded_total": _decimal_str(
                PaymentTransaction.objects.filter(status=PaymentTransaction.Status.REFUNDED).aggregate(
                    total=Sum("amount")
                )["total"]
            ),
            "failed_count": PaymentTransaction.objects.filter(
                status=PaymentTransaction.Status.FAILED
            ).count(),
            "cod_orders": all_orders.filter(payment_method=Order.PaymentMethod.COD).count(),
            "online_orders": all_orders.filter(payment_method=Order.PaymentMethod.RAZORPAY).count(),
        }

        recent_orders = all_orders.prefetch_related("items", "status_history")[:8]

        return Response(
            {
                "kpis": {
                    "total_orders": all_orders.count(),
                    "today_orders": today_orders.count(),
                    "total_sales": _decimal_str(total_sales),
                    "today_sales": _decimal_str(today_sales),
                    "estimated_commission": _decimal_str(commission_total),
                    "pending_orders": all_orders.filter(status__in=pending_statuses).count(),
                    "completed_orders": all_orders.filter(status=Order.Status.DELIVERED).count(),
                    "cancelled_orders": all_orders.filter(
                        status__in=[Order.Status.CANCELLED, Order.Status.REJECTED]
                    ).count(),
                    "total_customers": User.objects.filter(role=User.Role.CUSTOMER).count(),
                    "total_restaurants": Restaurant.objects.count(),
                    "approved_restaurants": Restaurant.objects.filter(
                        approval_status=Restaurant.ApprovalStatus.APPROVED, is_active=True
                    ).count(),
                    "pending_restaurants": Restaurant.objects.filter(
                        approval_status__in=[
                            Restaurant.ApprovalStatus.PENDING,
                            Restaurant.ApprovalStatus.DOCS_REQUESTED,
                        ]
                    ).count(),
                    "suspended_restaurants": Restaurant.objects.filter(
                        approval_status=Restaurant.ApprovalStatus.SUSPENDED
                    ).count(),
                    "total_delivery_partners": User.objects.filter(role=User.Role.DELIVERY).count(),
                    "active_delivery_partners": DeliveryPartnerProfile.objects.filter(
                        is_verified=True, is_online=True
                    ).count(),
                    "pending_delivery_applications": DeliveryPartnerProfile.objects.filter(
                        verification_status__in=[
                            DeliveryPartnerProfile.VerificationStatus.PENDING,
                            DeliveryPartnerProfile.VerificationStatus.DOCS_REQUESTED,
                        ]
                    ).count(),
                    "pending_restaurant_settlements": _decimal_str(pending_restaurant_settlements),
                    "pending_delivery_settlements": _decimal_str(pending_delivery_settlements),
                    "open_complaints": SupportTicket.objects.filter(
                        status__in=[
                            SupportTicket.Status.OPEN,
                            SupportTicket.Status.IN_PROGRESS,
                            SupportTicket.Status.WAITING_FOR_RESPONSE,
                        ]
                    ).count(),
                    "total_products": Product.objects.count(),
                },
                "best_selling_products": [
                    {
                        "product_id": row["product_id"],
                        "name": row["product_name_snapshot"],
                        "restaurant_name": row["order__restaurant__name"],
                        "quantity_sold": row["total_quantity"],
                        "revenue": _decimal_str(row["total_revenue"]),
                    }
                    for row in best_selling
                ],
                "restaurant_performance": [
                    {
                        "restaurant_id": r["restaurant_id"],
                        "name": r["restaurant__name"],
                        "city": r["restaurant__city"],
                        "orders_count": r["orders_count"],
                        "gross_revenue": _decimal_str(r["gross_revenue"]),
                    }
                    for r in restaurant_perf
                ],
                "delivery_performance": [
                    {
                        "partner_id": d["delivery_partner_id"],
                        "username": d["delivery_partner__username"],
                        "completed_count": d["completed_count"],
                        "total_earnings": _decimal_str(d["total_earnings"]),
                    }
                    for d in delivery_perf
                ],
                "coupon_performance": [
                    {
                        "code": c.code,
                        "title": c.title,
                        "used_count": c.used_count,
                        "usage_limit": c.usage_limit,
                        "is_active": c.is_active,
                    }
                    for c in coupon_perf
                ],
                "payment_summary": payment_summary,
                "sales_trend": sales_trend,
                "recent_orders": OrderSerializer(recent_orders, many=True).data,
            }
        )


class AdminReportExportCSVView(APIView):
    """Download CSV platform reports (orders, restaurants, delivery, coupons, payments)."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        report_type = (request.query_params.get("type") or "orders").strip().lower()
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="zestora_{report_type}_report.csv"'
        writer = csv.writer(response)

        if report_type == "restaurants":
            writer.writerow(
                ["ID", "Name", "City", "Approval Status", "Commission %", "Active", "Rating", "Total Ratings"]
            )
            for r in Restaurant.objects.all().order_by("id"):
                writer.writerow(
                    [r.id, r.name, r.city, r.approval_status, r.commission_percentage, r.is_active, r.rating, r.total_ratings]
                )
        elif report_type == "delivery":
            writer.writerow(
                ["Assignment ID", "Order Number", "Delivery Partner", "Status", "Earning", "Settlement Status", "Delivered At"]
            )
            for a in DeliveryAssignment.objects.select_related("order", "delivery_partner").all():
                writer.writerow(
                    [
                        a.id,
                        a.order.order_number,
                        a.delivery_partner.username,
                        a.status,
                        a.total_earning,
                        a.settlement_status,
                        a.delivered_at or "",
                    ]
                )
        elif report_type == "coupons":
            writer.writerow(["Code", "Title", "Type", "Value", "Used Count", "Usage Limit", "Active"])
            for c in Coupon.objects.all():
                writer.writerow([c.code, c.title, c.discount_type, c.discount_value, c.used_count, c.usage_limit or "", c.is_active])
        elif report_type == "payments":
            writer.writerow(["ID", "Order Number", "Customer", "Method", "Amount", "Status", "Gateway Payment ID", "Created At"])
            for p in PaymentTransaction.objects.select_related("order", "customer").all():
                writer.writerow(
                    [p.id, p.order.order_number, p.customer.username, p.payment_method, p.amount, p.status, p.gateway_payment_id, p.created_at]
                )
        else:
            qs = _filter_orders_by_dates(
                Order.objects.select_related("restaurant", "customer").all(), request
            )
            writer.writerow(
                [
                    "Order Number",
                    "Restaurant",
                    "Customer",
                    "Subtotal",
                    "Discount",
                    "Tax",
                    "Delivery Fee",
                    "Platform Fee",
                    "Final Total",
                    "Commission Rate %",
                    "Commission Amount",
                    "Restaurant Earning",
                    "Payment Method",
                    "Payment Status",
                    "Order Status",
                    "Created At",
                ]
            )
            for o in qs:
                writer.writerow(
                    [
                        o.order_number,
                        o.restaurant.name,
                        o.customer.username,
                        o.subtotal,
                        o.discount_amount,
                        o.tax_amount,
                        o.delivery_fee,
                        o.platform_fee,
                        o.final_total,
                        o.effective_commission_rate,
                        o.effective_commission_amount,
                        o.effective_restaurant_earning,
                        o.payment_method,
                        o.payment_status,
                        o.status,
                        o.created_at,
                    ]
                )
        return response


class PartnerReportsOverviewView(APIView):
    """Sales, payout, and best-selling dish analytics scoped strictly to partner's own restaurant."""

    permission_classes = [IsRestaurantPartnerRole]

    def get(self, request):
        restaurant = (
            Restaurant.objects.filter(owner=request.user).order_by("-created_at").first()
        )
        if restaurant is None:
            return Response(
                {"detail": "No restaurant assigned to your account."},
                status=status.HTTP_404_NOT_FOUND,
            )

        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        seven_days_ago = today_start - timedelta(days=6)

        orders = Order.objects.filter(restaurant=restaurant)
        valid_orders = orders.exclude(
            status__in=[Order.Status.CANCELLED, Order.Status.REJECTED, Order.Status.FAILED]
        )
        today_orders = orders.filter(created_at__gte=today_start)

        gross_sales = valid_orders.aggregate(total=Sum("subtotal"))["total"] or Decimal("0.00")
        today_sales = (
            today_orders.exclude(
                status__in=[Order.Status.CANCELLED, Order.Status.REJECTED, Order.Status.FAILED]
            ).aggregate(total=Sum("subtotal"))["total"]
            or Decimal("0.00")
        )
        commission_amount = (
            gross_sales * (restaurant.commission_percentage or Decimal("0.00")) / Decimal("100")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        net_payout = max(gross_sales - commission_amount, Decimal("0.00"))

        best_selling = (
            OrderItem.objects.filter(
                order__restaurant=restaurant,
                order__status=Order.Status.DELIVERED,
            )
            .values("product_id", "product_name_snapshot")
            .annotate(
                quantity_sold=Sum("quantity"),
                revenue=Sum("item_subtotal"),
            )
            .order_by("-quantity_sold")[:6]
        )

        trend_rows = (
            valid_orders.filter(created_at__gte=seven_days_ago)
            .annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(orders_count=Count("id"), revenue=Sum("subtotal"))
            .order_by("day")
        )
        trend_map = {
            str(row["day"]): {
                "date": str(row["day"]),
                "orders": row["orders_count"],
                "revenue": _decimal_str(row["revenue"]),
            }
            for row in trend_rows
        }
        sales_trend = []
        for offset in range(7):
            day_str = str((seven_days_ago + timedelta(days=offset)).date())
            sales_trend.append(
                trend_map.get(day_str, {"date": day_str, "orders": 0, "revenue": "0.00"})
            )

        return Response(
            {
                "restaurant": {
                    "id": restaurant.id,
                    "name": restaurant.name,
                    "commission_percentage": str(restaurant.commission_percentage),
                    "rating": str(restaurant.rating),
                    "total_ratings": restaurant.total_ratings,
                },
                "kpis": {
                    "total_orders": orders.count(),
                    "today_orders": today_orders.count(),
                    "completed_orders": orders.filter(status=Order.Status.DELIVERED).count(),
                    "cancelled_or_rejected": orders.filter(
                        status__in=[Order.Status.CANCELLED, Order.Status.REJECTED]
                    ).count(),
                    "gross_sales": _decimal_str(gross_sales),
                    "today_sales": _decimal_str(today_sales),
                    "platform_commission": _decimal_str(commission_amount),
                    "net_payout": _decimal_str(net_payout),
                    "active_dishes": Product.objects.filter(
                        restaurant=restaurant, is_available=True
                    ).count(),
                },
                "best_selling_products": [
                    {
                        "product_id": row["product_id"],
                        "name": row["product_name_snapshot"],
                        "quantity_sold": row["quantity_sold"],
                        "revenue": _decimal_str(row["revenue"]),
                    }
                    for row in best_selling
                ],
                "sales_trend": sales_trend,
            }
        )
