from datetime import time
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Restaurant


User = get_user_model()


def _make_test_image(name="logo.png"):
    buffer = BytesIO()
    Image.new("RGB", (10, 10), color=(255, 110, 30)).save(buffer, format="PNG")
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type="image/png")


class RestaurantAPITests(APITestCase):
    """Tests for restaurant listing, location filtering, image validation, and admin RBAC."""

    def setUp(self):
        self.customer = User.objects.create_user(
            username="cust_r",
            email="cust_r@example.com",
            password="StrongPassword123!",
            role=User.Role.CUSTOMER,
        )
        self.admin = User.objects.create_user(
            username="admin_r",
            email="admin_r@example.com",
            password="StrongPassword123!",
            role=User.Role.ADMIN,
        )

        self.r1 = Restaurant.objects.create(
            name="Saffron Kitchen",
            tagline="Royal Awadhi & Biryani",
            cuisine_types="North Indian, Biryani",
            address="12 MG Road",
            area="Indiranagar",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560038",
            contact_number="9876543210",
            email="saffron@example.com",
            opening_time=time(10, 0),
            closing_time=time(23, 0),
            estimated_delivery_minutes=25,
            average_cost_for_two=500,
            is_featured=True,
            is_open=True,
            is_active=True,
        )
        self.r2 = Restaurant.objects.create(
            name="Hidden Closed Cafe",
            cuisine_types="Cafe, Desserts",
            address="45 Linking Road",
            area="Bandra",
            city="Mumbai",
            state="Maharashtra",
            postal_code="400050",
            contact_number="9123456789",
            email="hidden@example.com",
            opening_time=time(9, 0),
            closing_time=time(21, 0),
            is_active=False,
        )

        self.public_list_url = reverse("restaurant_list")
        self.locations_url = reverse("restaurant_locations")
        self.admin_manage_url = reverse("admin_restaurant_list_create")

    def test_public_list_only_shows_active_restaurants_and_filters_by_location(self):
        res = self.client.get(self.public_list_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["slug"], self.r1.slug)

        filtered = self.client.get(self.public_list_url, {"city": "Bengaluru", "cuisine": "Biryani"})
        self.assertEqual(filtered.data["count"], 1)

        no_match = self.client.get(self.public_list_url, {"city": "Delhi"})
        self.assertEqual(no_match.data["count"], 0)

    def test_locations_endpoint_returns_active_db_locations(self):
        res = self.client.get(self.locations_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["cities"], ["Bengaluru"])
        self.assertEqual(res.data["areas"], [{"area": "Indiranagar", "city": "Bengaluru"}])
        self.assertIn("Biryani", res.data["cuisines"])

    def test_customer_cannot_create_restaurant_but_admin_can(self):
        payload = {
            "name": "Spice Bowl",
            "cuisine_types": "South Indian, Dosa",
            "address": "77 Church Street",
            "area": "Koramangala",
            "city": "Bengaluru",
            "state": "Karnataka",
            "postal_code": "560034",
            "contact_number": "9988776655",
            "email": "spice@example.com",
            "opening_time": "08:00:00",
            "closing_time": "22:30:00",
        }

        self.client.force_authenticate(user=self.customer)
        denied = self.client.post(self.admin_manage_url, payload, format="json")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin)
        created = self.client.post(
            self.admin_manage_url,
            {**payload, "logo": _make_test_image()},
            format="multipart",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.data["slug"], "spice-bowl")

    def test_invalid_image_upload_is_rejected(self):
        self.client.force_authenticate(user=self.admin)
        fake_image = SimpleUploadedFile("fake.jpg", b"not-an-image", content_type="image/jpeg")
        res = self.client.post(
            self.admin_manage_url,
            {
                "name": "Bad Image Bistro",
                "cuisine_types": "Italian",
                "address": "1 Main St",
                "area": "HSR",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560102",
                "contact_number": "9000011111",
                "email": "bad@example.com",
                "opening_time": "10:00:00",
                "closing_time": "22:00:00",
                "logo": fake_image,
            },
            format="multipart",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("logo", res.data)

    def test_partner_restaurant_registration_and_admin_approval_commission(self):
        partner1 = User.objects.create_user(
            username="partner1",
            email="partner1@example.com",
            password="StrongPassword123!",
            role=User.Role.RESTAURANT,
        )
        partner2 = User.objects.create_user(
            username="partner2",
            email="partner2@example.com",
            password="StrongPassword123!",
            role=User.Role.RESTAURANT,
        )

        self.client.force_authenticate(user=partner1)
        create_res = self.client.post(
            reverse("partner_restaurant_list_create"),
            {
                "name": "Tandoor Express",
                "cuisine_types": "North Indian, Tandoor",
                "address": "10 Residency Road",
                "area": "MG Road",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560025",
                "contact_number": "9888877777",
                "email": "tandoor@example.com",
                "opening_time": "11:00:00",
                "closing_time": "23:00:00",
                "approval_status": "APPROVED",  # Must be ignored for partner
                "commission_percentage": "1.00",  # Must be ignored for partner
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_res.data["approval_status"], Restaurant.ApprovalStatus.PENDING)
        self.assertEqual(create_res.data["commission_percentage"], "15.00")

        # Pending restaurant must not appear in public listing yet
        public_res = self.client.get(self.public_list_url, {"search": "Tandoor Express"})
        self.assertEqual(public_res.data["count"], 0)

        # Other partner cannot edit partner1's restaurant (403 Forbidden)
        self.client.force_authenticate(user=partner2)
        forbidden = self.client.patch(
            reverse("partner_restaurant_detail", kwargs={"pk": create_res.data["id"]}),
            {"is_open": False},
            format="json",
        )
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        # Partner1 fetches single assigned restaurant directly; Partner2 gets 404 (not assigned)
        self.client.force_authenticate(user=partner1)
        assigned_res = self.client.get(reverse("partner_assigned_restaurant"))
        self.assertEqual(assigned_res.status_code, status.HTTP_200_OK)
        self.assertEqual(assigned_res.data["name"], "Tandoor Express")

        # Partner1 cannot register a second restaurant under the same account
        second_attempt = self.client.post(
            reverse("partner_assigned_restaurant"),
            {
                "name": "Duplicate Bistro",
                "cuisine_types": "Cafe",
                "address": "20 Main St",
                "area": "MG Road",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560025",
                "contact_number": "9888800000",
                "email": "dup@example.com",
                "opening_time": "10:00:00",
                "closing_time": "22:00:00",
            },
            format="json",
        )
        self.assertEqual(second_attempt.status_code, status.HTTP_400_BAD_REQUEST)

        self.client.force_authenticate(user=partner2)
        unassigned = self.client.get(reverse("partner_assigned_restaurant"))
        self.assertEqual(unassigned.status_code, status.HTTP_404_NOT_FOUND)

        # Platform Admin approves restaurant and sets 18% commission
        self.client.force_authenticate(user=self.admin)
        approve_res = self.client.patch(
            reverse("admin_restaurant_detail", kwargs={"pk": create_res.data["id"]}),
            {
                "approval_status": Restaurant.ApprovalStatus.APPROVED,
                "commission_percentage": "18.00",
            },
            format="json",
        )
        self.assertEqual(approve_res.status_code, status.HTTP_200_OK)
        self.assertEqual(approve_res.data["approval_status"], Restaurant.ApprovalStatus.APPROVED)
        self.assertEqual(approve_res.data["commission_percentage"], "18.00")

        # Now visible on public listing
        public_after = self.client.get(self.public_list_url, {"search": "Tandoor Express"})
        self.assertEqual(public_after.data["count"], 1)
