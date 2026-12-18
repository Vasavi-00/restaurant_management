from datetime import time
from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import DeliveryPartnerProfile
from addresses.models import Address
from menu.models import Category
from orders.models import Order, OrderItem
from products.models import Product
from restaurants.models import Restaurant
from .models import DeliveryAssignment


User = get_user_model()


def _make_png(name="doc.png"):
    buf = BytesIO()
    Image.new("RGB", (12, 12), color=(240, 110, 30)).save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type="image/png")


class DeliveryPartnerPortalTests(APITestCase):
    """End-to-end tests for KYC registration, approval, availability, 5-stage OTP delivery, earnings & RBAC."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username="dp_admin",
            email="dp_admin@example.com",
            password="StrongPassword123!",
            role=User.Role.ADMIN,
        )
        self.customer = User.objects.create_user(
            username="dp_cust",
            email="dp_cust@example.com",
            password="StrongPassword123!",
            phone="9876543210",
            role=User.Role.CUSTOMER,
        )
        self.partner_owner = User.objects.create_user(
            username="dp_rest_owner",
            email="dp_rest@example.com",
            password="StrongPassword123!",
            role=User.Role.RESTAURANT,
        )
        self.restaurant = Restaurant.objects.create(
            name="Delivery Test Kitchen",
            cuisine_types="Biryani",
            address="12 Main St",
            area="Indiranagar",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560038",
            contact_number="9988776655",
            email="kitchen@example.com",
            opening_time=time(9, 0),
            closing_time=time(23, 0),
            delivery_fee=Decimal("35.00"),
            owner=self.partner_owner,
            approval_status=Restaurant.ApprovalStatus.APPROVED,
        )
        cat = Category.objects.create(name="Biryani", is_active=True)
        self.product = Product.objects.create(
            restaurant=self.restaurant,
            category=cat,
            name="Chicken Biryani",
            price=Decimal("520.00"),
        )
        self.address = Address.objects.create(
            user=self.customer,
            label="HOME",
            full_name="Test Customer",
            phone="9876543210",
            house_number="42",
            street="100 Feet Road",
            area="Indiranagar",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560038",
        )
        self.order = Order.objects.create(
            customer=self.customer,
            restaurant=self.restaurant,
            delivery_address=self.address,
            delivery_address_snapshot={
                "full_name": "Test Customer",
                "phone": "9876543210",
                "area": "Indiranagar",
                "city": "Bengaluru",
                "formatted_address": self.address.formatted_address,
            },
            subtotal=Decimal("520.00"),
            delivery_fee=Decimal("35.00"),
            tax_amount=Decimal("26.00"),
            platform_fee=Decimal("5.00"),
            final_total=Decimal("586.00"),
            payment_method=Order.PaymentMethod.COD,
            status=Order.Status.READY_FOR_PICKUP,
        )
        OrderItem.objects.create(
            order=self.order,
            product=self.product,
            product_name_snapshot=self.product.name,
            unit_price_snapshot=self.product.price,
            quantity=1,
            item_subtotal=self.product.price,
        )

    def test_full_delivery_partner_registration_kyc_dispatch_otp_and_earnings(self):
        # 1. Public delivery partner registration with KYC docs -> starts PENDING
        reg_res = self.client.post(
            reverse("register_delivery"),
            {
                "username": "rider_one",
                "email": "rider1@example.com",
                "first_name": "Ravi",
                "last_name": "Kumar",
                "phone": "9900112233",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
                "residential_address": "18 Cross Road",
                "city": "Bengaluru",
                "vehicle_type": "BIKE",
                "vehicle_number": "KA01XY9876",
                "license_number": "KA0120200012345",
                "id_document_type": "AADHAAR",
                "id_document_number": "123456789012",
                "bank_account_holder": "Ravi Kumar",
                "bank_account_number": "112233445566",
                "bank_ifsc_code": "HDFC0001234",
                "bank_name": "HDFC Bank",
                "profile_photo": _make_png("photo.png"),
                "id_document": _make_png("id.png"),
            },
            format="multipart",
        )
        self.assertEqual(reg_res.status_code, status.HTTP_201_CREATED)
        rider1_id = reg_res.data["user"]["id"]
        rider1_token = reg_res.data["access"]

        # Unverified partner cannot go online
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {rider1_token}")
        blocked_online = self.client.post(
            reverse("delivery_availability"),
            {"is_online": True},
            format="json",
        )
        self.assertEqual(blocked_online.status_code, status.HTTP_403_FORBIDDEN)

        # 2. Platform Admin inspects applications & approves Rider 1
        self.client.credentials()
        self.client.force_authenticate(user=self.admin)
        apps_res = self.client.get(reverse("admin_delivery_applications"))
        self.assertEqual(apps_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(apps_res.data), 1)

        approve_res = self.client.post(
            reverse("admin_review_delivery_application", kwargs={"user_id": rider1_id}),
            {"verification_status": "APPROVED", "verification_notes": "All KYC verified"},
            format="json",
        )
        self.assertEqual(approve_res.status_code, status.HTTP_200_OK)
        self.assertTrue(approve_res.data["is_verified"])

        # 3. Rider 1 goes online and Platform Admin auto-dispatches order
        rider1 = User.objects.get(pk=rider1_id)
        self.client.force_authenticate(user=rider1)
        go_online = self.client.post(
            reverse("delivery_availability"),
            {"is_online": True},
            format="json",
        )
        self.assertEqual(go_online.status_code, status.HTTP_200_OK)
        self.assertTrue(go_online.data["is_online"])

        self.client.force_authenticate(user=self.admin)
        dispatch_res = self.client.post(
            reverse("admin_auto_dispatch_order", kwargs={"order_number": self.order.order_number})
        )
        self.assertEqual(dispatch_res.status_code, status.HTTP_201_CREATED)
        assignment_id = dispatch_res.data["id"]

        # Pickup OTP must NOT be exposed directly to delivery partner
        self.assertNotIn("pickup_otp", dispatch_res.data)
        self.assertNotIn("delivery_otp", dispatch_res.data)

        # 4. Rider 1 accepts assignment (cannot go offline during active delivery)
        self.client.force_authenticate(user=rider1)
        accept_res = self.client.post(
            reverse("delivery_assignment_respond", kwargs={"pk": assignment_id}),
            {"action": "ACCEPT"},
            format="json",
        )
        self.assertEqual(accept_res.status_code, status.HTTP_200_OK)
        self.assertEqual(accept_res.data["status"], DeliveryAssignment.Status.ACCEPTED)

        offline_blocked = self.client.post(
            reverse("delivery_availability"),
            {"is_online": False},
            format="json",
        )
        self.assertEqual(offline_blocked.status_code, status.HTTP_400_BAD_REQUEST)

        # Stage 2: Arrived at restaurant
        arrived_res = self.client.post(
            reverse("delivery_assignment_stage", kwargs={"pk": assignment_id}),
            {"stage": DeliveryAssignment.Status.ARRIVED_AT_RESTAURANT},
            format="json",
        )
        self.assertEqual(arrived_res.status_code, status.HTTP_200_OK)

        # Stage 3: Wrong pickup OTP rejected; valid OTP from assignment succeeds
        assignment = DeliveryAssignment.objects.get(pk=assignment_id)
        bad_pickup = self.client.post(
            reverse("delivery_assignment_stage", kwargs={"pk": assignment_id}),
            {"stage": DeliveryAssignment.Status.PICKED_UP, "otp": "0000"},
            format="json",
        )
        self.assertEqual(bad_pickup.status_code, status.HTTP_400_BAD_REQUEST)

        good_pickup = self.client.post(
            reverse("delivery_assignment_stage", kwargs={"pk": assignment_id}),
            {"stage": DeliveryAssignment.Status.PICKED_UP, "otp": assignment.pickup_otp},
            format="json",
        )
        self.assertEqual(good_pickup.status_code, status.HTTP_200_OK)

        # Stage 4: Out for delivery + genuine GPS share
        out_res = self.client.post(
            reverse("delivery_assignment_stage", kwargs={"pk": assignment_id}),
            {"stage": DeliveryAssignment.Status.OUT_FOR_DELIVERY},
            format="json",
        )
        self.assertEqual(out_res.status_code, status.HTTP_200_OK)

        gps_res = self.client.post(
            reverse("delivery_assignment_location", kwargs={"pk": assignment_id}),
            {"latitude": "12.971599", "longitude": "77.594566"},
            format="json",
        )
        self.assertEqual(gps_res.status_code, status.HTTP_200_OK)

        # Stage 5: Wrong customer OTP rejected; valid delivery OTP completes delivery & stops GPS
        bad_deliv = self.client.post(
            reverse("delivery_assignment_stage", kwargs={"pk": assignment_id}),
            {"stage": DeliveryAssignment.Status.DELIVERED, "otp": "0000"},
            format="json",
        )
        self.assertEqual(bad_deliv.status_code, status.HTTP_400_BAD_REQUEST)

        good_deliv = self.client.post(
            reverse("delivery_assignment_stage", kwargs={"pk": assignment_id}),
            {"stage": DeliveryAssignment.Status.DELIVERED, "otp": assignment.delivery_otp},
            format="json",
        )
        self.assertEqual(good_deliv.status_code, status.HTTP_200_OK)
        self.assertEqual(good_deliv.data["status"], DeliveryAssignment.Status.DELIVERED)

        rider1.delivery_profile.refresh_from_db()
        self.assertIsNone(rider1.delivery_profile.last_latitude)

        # 5. Earnings calculated on backend (35.00 fee + 15.00 bonus for order >= 500 = 50.00)
        earn_res = self.client.get(reverse("delivery_earnings"))
        self.assertEqual(earn_res.status_code, status.HTTP_200_OK)
        self.assertEqual(earn_res.data["summary"]["today_earnings"], "50.00")
        self.assertEqual(earn_res.data["summary"]["pending_amount"], "50.00")

        # Admin settles earning -> moves from pending to settled
        self.client.force_authenticate(user=self.admin)
        settle_res = self.client.post(
            reverse("admin_settle_delivery_earning", kwargs={"pk": assignment_id})
        )
        self.assertEqual(settle_res.status_code, status.HTTP_200_OK)
        self.assertEqual(settle_res.data["settlement_status"], "SETTLED")

        self.client.force_authenticate(user=rider1)
        earn_after = self.client.get(reverse("delivery_earnings"))
        self.assertEqual(earn_after.data["summary"]["settled_amount"], "50.00")
        self.assertEqual(earn_after.data["summary"]["pending_amount"], "0.00")

        # Support ticket creation
        ticket_res = self.client.post(
            reverse("delivery_support"),
            {
                "category": "EARNINGS_ISSUE",
                "subject": "Bonus check",
                "description": "Confirming settlement cycle",
            },
            format="json",
        )
        self.assertEqual(ticket_res.status_code, status.HTTP_201_CREATED)

    def test_cross_partner_and_role_isolation(self):
        rider_a = User.objects.create_user(
            username="iso_rider_a",
            email="ra@example.com",
            password="StrongPassword123!",
            role=User.Role.DELIVERY,
        )
        DeliveryPartnerProfile.objects.create(
            user=rider_a,
            verification_status=DeliveryPartnerProfile.VerificationStatus.APPROVED,
            is_online=True,
        )
        rider_b = User.objects.create_user(
            username="iso_rider_b",
            email="rb@example.com",
            password="StrongPassword123!",
            role=User.Role.DELIVERY,
        )
        DeliveryPartnerProfile.objects.create(
            user=rider_b,
            verification_status=DeliveryPartnerProfile.VerificationStatus.APPROVED,
            is_online=True,
        )

        assignment = DeliveryAssignment.objects.create(
            order=self.order,
            delivery_partner=rider_a,
        )

        # Rider B cannot accept or advance Rider A's assignment
        self.client.force_authenticate(user=rider_b)
        self.assertEqual(
            self.client.post(
                reverse("delivery_assignment_respond", kwargs={"pk": assignment.pk}),
                {"action": "ACCEPT"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Customer cannot access delivery dashboard
        self.client.force_authenticate(user=self.customer)
        self.assertEqual(
            self.client.get(reverse("delivery_dashboard")).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Delivery partner cannot access restaurant partner menu management or admin endpoints
        self.client.force_authenticate(user=rider_a)
        self.assertEqual(
            self.client.get(reverse("partner_product_list_create")).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get(reverse("admin_delivery_applications")).status_code,
            status.HTTP_403_FORBIDDEN,
        )
