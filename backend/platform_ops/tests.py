from datetime import time
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from notifications.models import Notification
from orders.models import Order, OrderItem
from payments.models import PaymentTransaction
from platform_ops.models import AuditLog, CommissionHistory, PlatformSettingHistory, RestaurantSettlement
from products.models import Product
from restaurants.models import Restaurant
from reviews.models import Review


User = get_user_model()


class AdminPortalSecurityAndOperationsTests(APITestCase):
    """Comprehensive verification of Admin Portal RBAC, approvals, commissions, settlements, support & moderation."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username="plat_admin",
            email="plat_admin@example.com",
            password="StrongPassword123!",
            role=User.Role.ADMIN,
        )
        self.customer = User.objects.create_user(
            username="plat_cust",
            email="plat_cust@example.com",
            password="StrongPassword123!",
            phone="9876501122",
            role=User.Role.CUSTOMER,
        )
        self.partner = User.objects.create_user(
            username="plat_partner",
            email="plat_partner@example.com",
            password="StrongPassword123!",
            role=User.Role.RESTAURANT,
        )
        self.delivery = User.objects.create_user(
            username="plat_delivery",
            email="plat_delivery@example.com",
            password="StrongPassword123!",
            role=User.Role.DELIVERY,
        )

        self.restaurant = Restaurant.objects.create(
            name="Royal Spice Hub",
            cuisine_types="North Indian, Biryani",
            address="12 MG Road",
            area="MG Road",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560001",
            contact_number="08040001122",
            email="royal@example.com",
            opening_time=time(9, 0),
            closing_time=time(23, 0),
            approval_status=Restaurant.ApprovalStatus.PENDING,
            commission_percentage=Decimal("15.00"),
            owner=self.partner,
        )
        self.dish = Product.objects.create(
            restaurant=self.restaurant,
            name="Dum Biryani",
            price=Decimal("200.00"),
            is_available=True,
        )
        self.delivered_order = Order.objects.create(
            customer=self.customer,
            restaurant=self.restaurant,
            delivery_address_snapshot={"city": "Bengaluru", "formatted_address": "100 Feet Rd"},
            subtotal=Decimal("400.00"),
            discount_amount=Decimal("0.00"),
            tax_amount=Decimal("20.00"),
            delivery_fee=Decimal("30.00"),
            platform_fee=Decimal("5.00"),
            final_total=Decimal("455.00"),
            commission_rate_snapshot=Decimal("15.00"),
            commission_amount=Decimal("60.00"),
            restaurant_earning=Decimal("340.00"),
            payment_method=Order.PaymentMethod.COD,
            payment_status=Order.PaymentStatus.PAID,
            status=Order.Status.DELIVERED,
        )
        OrderItem.objects.create(
            order=self.delivered_order,
            product=self.dish,
            product_name_snapshot="Dum Biryani",
            unit_price_snapshot=Decimal("200.00"),
            quantity=2,
            item_subtotal=Decimal("400.00"),
        )
        self.paid_tx = PaymentTransaction.objects.create(
            order=self.delivered_order,
            customer=self.customer,
            payment_method=Order.PaymentMethod.COD,
            amount=Decimal("455.00"),
            status=PaymentTransaction.Status.PAID,
        )

    def test_non_admin_roles_cannot_access_admin_endpoints(self):
        admin_urls = [
            reverse("admin_platform_settings"),
            reverse("admin_audit_logs"),
            reverse("admin_commissions"),
            reverse("admin_support_tickets"),
            reverse("admin_review_list"),
            reverse("admin_broadcast_notification"),
            reverse("admin_reports_export_csv"),
            reverse("admin_customer_detail", args=[self.customer.id]),
        ]
        for user in (self.customer, self.partner, self.delivery):
            self.client.force_authenticate(user=user)
            for url in admin_urls:
                res = self.client.get(url)
                self.assertEqual(
                    res.status_code,
                    status.HTTP_403_FORBIDDEN,
                    f"Expected 403 for role={user.role} on {url}",
                )

    def test_restaurant_moderation_commission_history_and_settlement_idempotency(self):
        self.client.force_authenticate(user=self.admin)

        # 1. Docs requested without note -> 400
        bad_doc_req = self.client.post(
            reverse("admin_restaurant_review", args=[self.restaurant.id]),
            {"action": "DOCS_REQUESTED", "reason": ""},
            format="json",
        )
        self.assertEqual(bad_doc_req.status_code, status.HTTP_400_BAD_REQUEST)

        # 2. Approve restaurant -> becomes visible publicly + audited + notifies owner
        approve_res = self.client.post(
            reverse("admin_restaurant_review", args=[self.restaurant.id]),
            {"action": "APPROVED", "reason": "FSSAI verified"},
            format="json",
        )
        self.assertEqual(approve_res.status_code, status.HTTP_200_OK)
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.approval_status, Restaurant.ApprovalStatus.APPROVED)
        self.assertTrue(
            Notification.objects.filter(
                user=self.partner, event_type=Notification.EventType.RESTAURANT_STATUS
            ).exists()
        )

        # 3. Suspend restaurant -> hidden from public storefront
        suspend_res = self.client.post(
            reverse("admin_restaurant_review", args=[self.restaurant.id]),
            {"action": "SUSPENDED", "reason": "Hygiene inspection"},
            format="json",
        )
        self.assertEqual(suspend_res.status_code, status.HTTP_200_OK)
        self.assertEqual(Restaurant.objects.filter(approval_status="APPROVED", is_active=True).count(), 0)

        # 4. Update commission rate -> historical order commission_amount remains 60.00
        comm_res = self.client.post(
            reverse("admin_restaurant_commission_update", args=[self.restaurant.id]),
            {"commission_percentage": "20.00", "reason": "Premium listing tier"},
            format="json",
        )
        self.assertEqual(comm_res.status_code, status.HTTP_200_OK)
        self.delivered_order.refresh_from_db()
        self.assertEqual(self.delivered_order.commission_amount, Decimal("60.00"))
        self.assertEqual(CommissionHistory.objects.filter(restaurant=self.restaurant).count(), 1)

        # 5. Create settlement batch -> 340.00 net payable; duplicate batch prevented (400)
        stl_res = self.client.post(
            reverse("admin_restaurant_settlement_create", args=[self.restaurant.id]),
            {"payout_notes": "NEFT-9901", "mark_settled": True},
            format="json",
        )
        self.assertEqual(stl_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(stl_res.data["net_payable"], "340.00")
        self.assertEqual(RestaurantSettlement.objects.count(), 1)

        dup_stl = self.client.post(
            reverse("admin_restaurant_settlement_create", args=[self.restaurant.id]),
            {"payout_notes": "Duplicate try"},
            format="json",
        )
        self.assertEqual(dup_stl.status_code, status.HTTP_400_BAD_REQUEST)

    def test_order_override_refund_guard_support_review_moderation_and_settings(self):
        # Customer files support ticket + leaves review
        self.client.force_authenticate(user=self.customer)
        tkt_res = self.client.post(
            reverse("support_tickets"),
            {
                "category": "ORDER_ISSUE",
                "priority": "HIGH",
                "order_number": self.delivered_order.order_number,
                "subject": "Raita missing",
                "description": "One raita cup was missing in bag.",
            },
            format="json",
        )
        self.assertEqual(tkt_res.status_code, status.HTTP_201_CREATED)
        ticket_id = tkt_res.data["id"]

        review = Review.objects.create(
            order=self.delivered_order,
            customer=self.customer,
            restaurant=self.restaurant,
            rating=1,
            comment="Spam complaint link http://bad.example",
            is_reported=True,
            report_reason="Contains spam URL",
        )

        # Create a second pending order to test Admin Override & Completed guard
        pending_order = Order.objects.create(
            customer=self.customer,
            restaurant=self.restaurant,
            delivery_address_snapshot={"city": "Bengaluru"},
            subtotal=Decimal("200.00"),
            final_total=Decimal("200.00"),
            payment_method=Order.PaymentMethod.COD,
            payment_status=Order.PaymentStatus.PAID,
            status=Order.Status.PENDING,
        )

        self.client.force_authenticate(user=self.admin)

        # Admin cannot override DELIVERED order
        locked_override = self.client.post(
            reverse("admin_order_override_status", args=[self.delivered_order.order_number]),
            {"status": "CANCELLED", "reason": "Try cancel delivered"},
            format="json",
        )
        self.assertEqual(locked_override.status_code, status.HTTP_400_BAD_REQUEST)

        # Admin cancels pending order with reason -> refunded + audited
        ok_override = self.client.post(
            reverse("admin_order_override_status", args=[pending_order.order_number]),
            {"status": "CANCELLED", "reason": "Customer requested emergency stop"},
            format="json",
        )
        self.assertEqual(ok_override.status_code, status.HTTP_200_OK)
        self.assertEqual(ok_override.data["status"], Order.Status.CANCELLED)

        # Resolve support ticket
        upd_tkt = self.client.patch(
            reverse("admin_support_ticket_update", args=[ticket_id]),
            {
                "status": "RESOLVED",
                "assigned_to": self.admin.id,
                "resolution_note": "Issued courtesy coupon.",
            },
            format="json",
        )
        self.assertEqual(upd_tkt.status_code, status.HTTP_200_OK)
        self.assertEqual(upd_tkt.data["status"], "RESOLVED")

        # Hide abusive review -> restaurant rating recalculates back to 0.00 / 0 reviews
        mod_res = self.client.post(
            reverse("admin_review_moderate", args=[review.id]),
            {"is_hidden": True, "moderation_reason": "Policy violation: external spam link"},
            format="json",
        )
        self.assertEqual(mod_res.status_code, status.HTTP_200_OK)
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.total_ratings, 0)

        # Refund COD paid transaction once, block second refund
        ref_ok = self.client.post(
            reverse("admin_payment_refund", args=[self.paid_tx.id]),
            {"reason": "Quality issue refund"},
            format="json",
        )
        self.assertEqual(ref_ok.status_code, status.HTTP_200_OK)
        ref_dup = self.client.post(
            reverse("admin_payment_refund", args=[self.paid_tx.id]),
            {"reason": "Duplicate"},
            format="json",
        )
        self.assertEqual(ref_dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Platform settings update creates history & audit log
        set_res = self.client.patch(
            reverse("admin_platform_settings"),
            {"gst_percentage": "6.00", "support_email": "care@zestora.app"},
            format="json",
        )
        self.assertEqual(set_res.status_code, status.HTTP_200_OK)
        self.assertEqual(PlatformSettingHistory.objects.count(), 1)
        self.assertTrue(AuditLog.objects.filter(action="SETTINGS_UPDATED").exists())

        # Announcements & CSV export
        ann_res = self.client.post(
            reverse("admin_broadcast_notification"),
            {"target_role": "CUSTOMER", "title": "Festive Deal", "message": "Flat ₹50 off!"},
            format="json",
        )
        self.assertEqual(ann_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ann_res.data["recipients_count"], 1)

        csv_res = self.client.get(reverse("admin_reports_export_csv"), {"type": "orders"})
        self.assertEqual(csv_res.status_code, status.HTTP_200_OK)
        self.assertIn("Order Number", csv_res.content.decode("utf-8"))
