from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Address


User = get_user_model()


class AddressAPITests(APITestCase):
    """Tests for customer saved delivery addresses, default switching, and ownership."""

    def setUp(self):
        self.user1 = User.objects.create_user(
            username="addr_u1",
            email="addr1@example.com",
            password="StrongPassword123!",
        )
        self.user2 = User.objects.create_user(
            username="addr_u2",
            email="addr2@example.com",
            password="StrongPassword123!",
        )
        self.list_url = reverse("address_list_create")

    def test_first_address_becomes_default_and_default_switches_atomically(self):
        self.client.force_authenticate(user=self.user1)

        res1 = self.client.post(
            self.list_url,
            {
                "label": "HOME",
                "full_name": "Ananya Rao",
                "phone": "9876543210",
                "house_number": "14B",
                "street": "100 Feet Road",
                "area": "Indiranagar",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560038",
                "is_default": False,
            },
            format="json",
        )
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)
        self.assertTrue(res1.data["is_default"])

        res2 = self.client.post(
            self.list_url,
            {
                "label": "WORK",
                "full_name": "Ananya Rao",
                "phone": "9876543210",
                "house_number": "Floor 5",
                "street": "Outer Ring Road",
                "area": "Bellandur",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560103",
                "is_default": True,
            },
            format="json",
        )
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)
        self.assertTrue(res2.data["is_default"])

        addr1 = Address.objects.get(pk=res1.data["id"])
        self.assertFalse(addr1.is_default)

        set_default_url = reverse("address_set_default", kwargs={"pk": addr1.pk})
        switch_res = self.client.post(set_default_url)
        self.assertEqual(switch_res.status_code, status.HTTP_200_OK)
        addr1.refresh_from_db()
        self.assertTrue(addr1.is_default)

    def test_user_cannot_access_another_users_address(self):
        addr = Address.objects.create(
            user=self.user1,
            label="HOME",
            full_name="Ananya",
            phone="9876543210",
            house_number="1",
            street="Main St",
            area="Indiranagar",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560038",
        )

        self.client.force_authenticate(user=self.user2)
        detail_url = reverse("address_detail", kwargs={"pk": addr.pk})
        res = self.client.get(detail_url)
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
