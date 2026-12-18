import hashlib
import hmac
from datetime import time
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import DeliveryPartnerProfile
from addresses.models import Address
from coupons.models import Coupon
from menu.models import Category
from notifications.models import Notification
from payments.models import PaymentTransaction
from products.models import Product
from restaurants.models import Restaurant
from .models import Order


User = get_user_model()


class CustomerJourneyAndSecurityTests(APITestCase):
    """End-to-end tests for cart, coupons, checkout, tracking, cancellation, payments, reviews & RBAC."""

    def setUp(self):
        self.customer_a = User.objects.create_user(
            username="cust_a",
            email="cust_a@example.com",
            password="StrongPassword123!",
            phone="9876543210",
            role=User.Role.CUSTOMER,
        )
        self.customer_b = User.objects.create_user(
            username="cust_b",
            email="cust_b@example.com",
            password="StrongPassword123!",
            phone="9876500001",
            role=User.Role.CUSTOMER,
        )
        self.partner_a = User.objects.create_user(
            username="partner_ord_a",
            email="partner_ord_a@example.com",
            password="StrongPassword123!",
            role=User.Role.RESTAURANT,
        )
        self.partner_b = User.objects.create_user(
            username="partner_ord_b",
            email="partner_ord_b@example.com",
            password="StrongPassword123!",
            role=User.Role.RESTAURANT,
        )
        self.delivery_a = User.objects.create_user(
            username="driver_a",
            email="driver_a@example.com",
            password="StrongPassword123!",
            phone="9998887771",
            role=User.Role.DELIVERY,
        )
        DeliveryPartnerProfile.objects.create(
            user=self.delivery_a,
            vehicle_type="BIKE",
            vehicle_number="KA01AA1111",
            verification_status=DeliveryPartnerProfile.VerificationStatus.APPROVED,
            is_online=True,
        )
        self.delivery_b = User.objects.create_user(
            username="driver_b",
            email="driver_b@example.com",
            password="StrongPassword123!",
            role=User.Role.DELIVERY,
        )
        DeliveryPartnerProfile.objects.create(
            user=self.delivery_b,
            vehicle_type="SCOOTER",
            vehicle_number="KA01BB2222",
            verification_status=DeliveryPartnerProfile.VerificationStatus.APPROVED,
            is_online=True,
        )
        self.admin = User.objects.create_user(
            username="admin_ord",
            email="admin_ord@example.com",
            password="StrongPassword123!",
            role=User.Role.ADMIN,
        )

        self.rest_a = Restaurant.objects.create(
            name="Saffron Kitchen",
            cuisine_types="Biryani",
            address="10 MG Road",
            area="Indiranagar",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560038",
            contact_number="9888877777",
            email="ra@example.com",
            opening_time=time(9, 0),
            closing_time=time(23, 0),
            minimum_order_amount=Decimal("150.00"),
            delivery_fee=Decimal("30.00"),
            owner=self.partner_a,
            approval_status=Restaurant.ApprovalStatus.APPROVED,
            is_open=True,
            is_active=True,
        )
        self.rest_b = Restaurant.objects.create(
            name="Mumbai Spice",
            cuisine_types="Chinese",
            address="22 Hill Road",
            area="Bandra",
            city="Mumbai",
            state="Maharashtra",
            postal_code="400050",
            contact_number="9777766666",
            email="rb@example.com",
            opening_time=time(9, 0),
            closing_time=time(23, 0),
            minimum_order_amount=Decimal("100.00"),
            delivery_fee=Decimal("25.00"),
            owner=self.partner_b,
            approval_status=Restaurant.ApprovalStatus.APPROVED,
            is_open=True,
            is_active=True,
        )

        cat = Category.objects.create(name="Biryani", is_active=True)
        self.dish_a = Product.objects.create(
            restaurant=self.rest_a,
            category=cat,
            name="Hyderabadi Dum Biryani",
            price=Decimal("300.00"),
            discounted_price=Decimal("250.00"),
            dietary_type=Product.DietaryType.NON_VEG,
            is_available=True,
        )
        self.dish_b = Product.objects.create(
            restaurant=self.rest_b,
            category=cat,
            name="Schezwan Noodles",
            price=Decimal("200.00"),
            dietary_type=Product.DietaryType.VEG,
            is_available=True,
        )

        self.addr_blr = Address.objects.create(
            user=self.customer_a,
            label="HOME",
            full_name="Customer A",
            phone="9876543210",
            house_number="12",
            street="100 Feet Road",
            area="Indiranagar",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560038",
        )
        self.addr_mum = Address.objects.create(
            user=self.customer_a,
            label="WORK",
            full_name="Customer A",
            phone="9876543210",
            house_number="5",
            street="Pali Hill",
            area="Bandra",
            city="Mumbai",
            state="Maharashtra",
            postal_code="400050",
        )

        self.coupon = Coupon.objects.create(
            code="SAVE50",
            title="Flat ₹50 Off",
            discount_type=Coupon.DiscountType.FIXED,
            discount_value=Decimal("50.00"),
            min_order_amount=Decimal("200.00"),
            is_active=True,
        )

    def test_complete_customer_to_delivery_lifecycle_and_reviews(self):
        # 1. Customer A adds dish from Restaurant B, then tries Restaurant A -> 409 conflict
        self.client.force_authenticate(user=self.customer_a)
        res_b = self.client.post(
            reverse("cart_add_item"),
            {"product_id": self.dish_b.id, "quantity": 1},
            format="json",
        )
        self.assertEqual(res_b.status_code, status.HTTP_200_OK)

        conflict = self.client.post(
            reverse("cart_add_item"),
            {"product_id": self.dish_a.id, "quantity": 2},
            format="json",
        )
        self.assertEqual(conflict.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(conflict.data["code"], "DIFFERENT_RESTAURANT")

        # Replace cart with Restaurant A dish (2 * effective 250 = 500.00)
        replaced = self.client.post(
            reverse("cart_add_item"),
            {"product_id": self.dish_a.id, "quantity": 2, "replace_cart": True},
            format="json",
        )
        self.assertEqual(replaced.status_code, status.HTTP_200_OK)
        self.assertEqual(replaced.data["totals"]["subtotal"], "500.00")

        # Apply coupon SAVE50 -> discount 50.00, taxable 450.00, tax 22.50, delivery 30.00, platform 5.00 => 507.50
        coupon_res = self.client.post(
            reverse("cart_apply_coupon"),
            {"code": "SAVE50"},
            format="json",
        )
        self.assertEqual(coupon_res.status_code, status.HTTP_200_OK)
        self.assertEqual(coupon_res.data["totals"]["discount_amount"], "50.00")
        self.assertEqual(coupon_res.data["totals"]["final_total"], "507.50")

        # 2. Address city mismatch check (Mumbai address for Bengaluru restaurant -> 400)
        bad_addr_res = self.client.post(
            reverse("order_checkout"),
            {
                "address_id": self.addr_mum.id,
                "payment_method": "COD",
            },
            format="json",
        )
        self.assertEqual(bad_addr_res.status_code, status.HTTP_400_BAD_REQUEST)

        # 3. Valid checkout with idempotency key (price tampering ignored on backend)
        checkout_res = self.client.post(
            reverse("order_checkout"),
            {
                "address_id": self.addr_blr.id,
                "payment_method": "COD",
                "delivery_instructions": "Ring bell",
                "idempotency_key": "idem-001",
                "final_total": "1.00",
            },
            format="json",
        )
        self.assertEqual(checkout_res.status_code, status.HTTP_201_CREATED)
        order_no = checkout_res.data["order_number"]
        self.assertEqual(checkout_res.data["final_total"], "507.50")
        self.assertEqual(checkout_res.data["status"], Order.Status.PENDING)

        # Duplicate submission with same idempotency_key returns existing order without creating a 2nd one
        dup_res = self.client.post(
            reverse("order_checkout"),
            {
                "address_id": self.addr_blr.id,
                "payment_method": "COD",
                "idempotency_key": "idem-001",
            },
            format="json",
        )
        self.assertEqual(dup_res.status_code, status.HTTP_200_OK)
        self.assertEqual(Order.objects.filter(customer=self.customer_a).count(), 1)

        # Customer B cannot view Customer A's order
        self.client.force_authenticate(user=self.customer_b)
        other_cust = self.client.get(
            reverse("customer_order_detail", kwargs={"order_number": order_no})
        )
        self.assertEqual(other_cust.status_code, status.HTTP_404_NOT_FOUND)

        # Customer A cannot review before delivery
        self.client.force_authenticate(user=self.customer_a)
        early_review = self.client.post(
            reverse("customer_reviews"),
            {"order_number": order_no, "rating": 5, "comment": "Too early"},
            format="json",
        )
        self.assertEqual(early_review.status_code, status.HTTP_400_BAD_REQUEST)

        # 4. Partner B cannot manage Partner A's order
        self.client.force_authenticate(user=self.partner_b)
        wrong_partner = self.client.post(
            reverse("partner_order_status", kwargs={"order_number": order_no}),
            {"status": Order.Status.CONFIRMED},
            format="json",
        )
        self.assertEqual(wrong_partner.status_code, status.HTTP_403_FORBIDDEN)

        # Partner A accepts, prepares, and marks Ready for Pickup
        self.client.force_authenticate(user=self.partner_a)
        for next_st in (
            Order.Status.CONFIRMED,
            Order.Status.PREPARING,
            Order.Status.READY_FOR_PICKUP,
        ):
            st_res = self.client.post(
                reverse("partner_order_status", kwargs={"order_number": order_no}),
                {"status": next_st},
                format="json",
            )
            self.assertEqual(st_res.status_code, status.HTTP_200_OK)

        # Customer A can no longer cancel once PREPARING/READY_FOR_PICKUP
        self.client.force_authenticate(user=self.customer_a)
        late_cancel = self.client.post(
            reverse("customer_order_cancel", kwargs={"order_number": order_no}),
            {"reason": "Changed mind"},
            format="json",
        )
        self.assertEqual(late_cancel.status_code, status.HTTP_400_BAD_REQUEST)

        # 5. Admin assigns Delivery A
        self.client.force_authenticate(user=self.admin)
        assign_res = self.client.post(
            reverse("admin_assign_delivery", kwargs={"order_number": order_no}),
            {"delivery_partner_id": self.delivery_a.id},
            format="json",
        )
        self.assertEqual(assign_res.status_code, status.HTTP_200_OK)
        self.assertEqual(assign_res.data["status"], Order.Status.DELIVERY_ASSIGNED)

        # Unassigned Delivery B is denied
        self.client.force_authenticate(user=self.delivery_b)
        wrong_driver = self.client.post(
            reverse("delivery_order_status", kwargs={"order_number": order_no}),
            {"status": Order.Status.PICKED_UP},
            format="json",
        )
        self.assertEqual(wrong_driver.status_code, status.HTTP_403_FORBIDDEN)

        # Delivery A marks Picked Up -> Out for Delivery -> Delivered (auto-pays COD)
        self.client.force_authenticate(user=self.delivery_a)
        for d_st in (
            Order.Status.PICKED_UP,
            Order.Status.OUT_FOR_DELIVERY,
            Order.Status.DELIVERED,
        ):
            d_res = self.client.post(
                reverse("delivery_order_status", kwargs={"order_number": order_no}),
                {"status": d_st},
                format="json",
            )
            self.assertEqual(d_res.status_code, status.HTTP_200_OK)
        self.assertEqual(d_res.data["payment_status"], Order.PaymentStatus.PAID)

        # 6. Customer A submits verified review -> updates restaurant rating, blocks duplicates
        self.client.force_authenticate(user=self.customer_a)
        rev_res = self.client.post(
            reverse("customer_reviews"),
            {"order_number": order_no, "rating": 5, "comment": "Amazing biryani!"},
            format="json",
        )
        self.assertEqual(rev_res.status_code, status.HTTP_201_CREATED)
        self.rest_a.refresh_from_db()
        self.assertEqual(self.rest_a.rating, Decimal("5.00"))
        self.assertEqual(self.rest_a.total_ratings, 1)

        dup_rev = self.client.post(
            reverse("customer_reviews"),
            {"order_number": order_no, "rating": 4, "comment": "Duplicate"},
            format="json",
        )
        self.assertEqual(dup_rev.status_code, status.HTTP_400_BAD_REQUEST)

        # Customer receives notifications across the lifecycle
        self.assertGreaterEqual(
            Notification.objects.filter(user=self.customer_a).count(), 5
        )

    def test_customer_cancel_before_preparation_and_favorites(self):
        self.client.force_authenticate(user=self.customer_a)
        self.client.post(
            reverse("cart_add_item"),
            {"product_id": self.dish_a.id, "quantity": 1},
            format="json",
        )
        order_res = self.client.post(
            reverse("order_checkout"),
            {"address_id": self.addr_blr.id, "payment_method": "COD"},
            format="json",
        )
        self.assertEqual(order_res.status_code, status.HTTP_201_CREATED)
        order_no = order_res.data["order_number"]

        cancel_res = self.client.post(
            reverse("customer_order_cancel", kwargs={"order_number": order_no}),
            {"reason": "Ordered wrong item"},
            format="json",
        )
        self.assertEqual(cancel_res.status_code, status.HTTP_200_OK)
        self.assertEqual(cancel_res.data["status"], Order.Status.CANCELLED)

        # Toggle favorites
        fav_r = self.client.post(
            reverse("favorite_restaurants"),
            {"restaurant_id": self.rest_a.id},
            format="json",
        )
        self.assertTrue(fav_r.data["favorited"])
        fav_p = self.client.post(
            reverse("favorite_products"),
            {"product_id": self.dish_a.id},
            format="json",
        )
        self.assertTrue(fav_p.data["favorited"])

    @override_settings(RAZORPAY_KEY_ID="rzp_test_key", RAZORPAY_KEY_SECRET="test_secret_123")
    def test_razorpay_signature_verification_rejects_tampered_and_accepts_valid(self):
        order = Order.objects.create(
            customer=self.customer_a,
            restaurant=self.rest_a,
            delivery_address=self.addr_blr,
            delivery_address_snapshot={"formatted_address": self.addr_blr.formatted_address},
            subtotal=Decimal("250.00"),
            final_total=Decimal("297.50"),
            payment_method=Order.PaymentMethod.RAZORPAY,
            payment_status=Order.PaymentStatus.PENDING,
        )
        tx = PaymentTransaction.objects.create(
            order=order,
            customer=self.customer_a,
            payment_method=Order.PaymentMethod.RAZORPAY,
            amount=order.final_total,
            gateway_order_id="order_rzp_123",
            status=PaymentTransaction.Status.CREATED,
        )

        self.client.force_authenticate(user=self.customer_a)
        tampered = self.client.post(
            reverse("razorpay_verify"),
            {
                "order_number": order.order_number,
                "razorpay_order_id": "order_rzp_123",
                "razorpay_payment_id": "pay_rzp_456",
                "razorpay_signature": "forged_signature",
            },
            format="json",
        )
        self.assertEqual(tampered.status_code, status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.FAILED)

        # Valid HMAC-SHA256 signature
        tx.status = PaymentTransaction.Status.CREATED
        tx.save(update_fields=["status"])
        valid_sig = hmac.new(
            b"test_secret_123",
            b"order_rzp_123|pay_rzp_456",
            hashlib.sha256,
        ).hexdigest()
        verified = self.client.post(
            reverse("razorpay_verify"),
            {
                "order_number": order.order_number,
                "razorpay_order_id": "order_rzp_123",
                "razorpay_payment_id": "pay_rzp_456",
                "razorpay_signature": valid_sig,
            },
            format="json",
        )
        self.assertEqual(verified.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.PAID)
