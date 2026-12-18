from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category


User = get_user_model()


class CategoryAPITests(APITestCase):
    """Tests for public active categories and Platform Admin category CRUD."""

    def setUp(self):
        self.customer = User.objects.create_user(
            username="cat_cust",
            email="cat_cust@example.com",
            password="StrongPassword123!",
            role=User.Role.CUSTOMER,
        )
        self.admin = User.objects.create_user(
            username="cat_admin",
            email="cat_admin@example.com",
            password="StrongPassword123!",
            role=User.Role.ADMIN,
        )
        self.active_cat = Category.objects.create(
            name="Biryani",
            description="Fragrant layered rice dishes",
            display_order=1,
            is_active=True,
        )
        self.hidden_cat = Category.objects.create(
            name="Seasonal Hidden",
            display_order=2,
            is_active=False,
        )

    def test_public_categories_only_shows_active(self):
        res = self.client.get(reverse("category_list"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        names = [item["name"] for item in res.data]
        self.assertIn("Biryani", names)
        self.assertNotIn("Seasonal Hidden", names)

    def test_only_admin_can_manage_categories(self):
        self.client.force_authenticate(user=self.customer)
        denied = self.client.post(
            reverse("admin_category_list_create"),
            {"name": "Pizza"},
            format="json",
        )
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin)
        created = self.client.post(
            reverse("admin_category_list_create"),
            {"name": "Pizza", "description": "Wood-fired crusts", "display_order": 2},
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.data["slug"], "pizza")
