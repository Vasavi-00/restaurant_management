from datetime import time
from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from menu.models import Category
from restaurants.models import Restaurant
from .models import Product


User = get_user_model()


class ProductAPITests(APITestCase):
    """Tests for product creation, auto-binding, Restaurant A vs B isolation, and customer/admin rules."""

    def setUp(self):
        self.partner_a = User.objects.create_user(
            username="partner_a",
            email="partner_a@example.com",
            password="StrongPassword123!",
            role=User.Role.RESTAURANT,
        )
        self.partner_b = User.objects.create_user(
            username="partner_b",
            email="partner_b@example.com",
            password="StrongPassword123!",
            role=User.Role.RESTAURANT,
        )
        self.customer = User.objects.create_user(
            username="cust_prod",
            email="cust_prod@example.com",
            password="StrongPassword123!",
            role=User.Role.CUSTOMER,
        )
        self.admin = User.objects.create_user(
            username="admin_prod",
            email="admin_prod@example.com",
            password="StrongPassword123!",
            role=User.Role.ADMIN,
        )

        self.rest_a = Restaurant.objects.create(
            name="Restaurant A Kitchen",
            cuisine_types="North Indian, Biryani",
            address="12 Main",
            area="Indiranagar",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560038",
            contact_number="9876543210",
            email="ra@example.com",
            opening_time=time(10, 0),
            closing_time=time(23, 0),
            owner=self.partner_a,
            approval_status=Restaurant.ApprovalStatus.APPROVED,
        )
        self.rest_b = Restaurant.objects.create(
            name="Restaurant B Bistro",
            cuisine_types="Pizza, Desserts",
            address="45 Cross",
            area="Bandra",
            city="Mumbai",
            state="Maharashtra",
            postal_code="400050",
            contact_number="9123456789",
            email="rb@example.com",
            opening_time=time(9, 0),
            closing_time=time(22, 0),
            owner=self.partner_b,
            approval_status=Restaurant.ApprovalStatus.APPROVED,
        )
        self.cat_biryani = Category.objects.create(name="Biryani", is_active=True)

    def test_partner_auto_binds_own_restaurant_and_cannot_touch_other_restaurant(self):
        # Partner A adds a product WITHOUT passing restaurant ID -> auto-bound to Restaurant A
        self.client.force_authenticate(user=self.partner_a)
        created_a = self.client.post(
            reverse("partner_product_list_create"),
            {
                "category": self.cat_biryani.id,
                "name": "Restaurant A Special Biryani",
                "price": "320.00",
                "discounted_price": "279.00",
                "dietary_type": "VEG",
                "is_bestseller": True,
            },
            format="json",
        )
        self.assertEqual(created_a.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created_a.data["restaurant"], self.rest_a.id)
        self.assertEqual(created_a.data["effective_price"], "279.00")

        # Partner A tries to create a product targeting Restaurant B -> 403 Forbidden
        cross_create = self.client.post(
            reverse("partner_product_list_create"),
            {
                "restaurant": self.rest_b.id,
                "category": self.cat_biryani.id,
                "name": "Hacked Pizza",
                "price": "199.00",
                "dietary_type": "VEG",
            },
            format="json",
        )
        self.assertEqual(cross_create.status_code, status.HTTP_403_FORBIDDEN)

        # Partner B adds their own product
        self.client.force_authenticate(user=self.partner_b)
        created_b = self.client.post(
            reverse("partner_product_list_create"),
            {
                "name": "Restaurant B Margherita",
                "price": "299.00",
                "dietary_type": "VEG",
            },
            format="json",
        )
        self.assertEqual(created_b.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created_b.data["restaurant"], self.rest_b.id)

        # Partner A lists partner menu -> sees ONLY Restaurant A's dish
        self.client.force_authenticate(user=self.partner_a)
        list_a = self.client.get(reverse("partner_product_list_create"))
        self.assertEqual(list_a.status_code, status.HTTP_200_OK)
        names_a = [item["name"] for item in list_a.data]
        self.assertEqual(names_a, ["Restaurant A Special Biryani"])

        # Partner A tries to filter by Restaurant B's ID -> 403 Forbidden
        filter_b = self.client.get(
            reverse("partner_product_list_create"),
            {"restaurant": self.rest_b.id},
        )
        self.assertEqual(filter_b.status_code, status.HTTP_403_FORBIDDEN)

        # Partner A tries to view, edit, or delete Restaurant B's dish -> 403 Forbidden
        b_detail_url = reverse("partner_product_detail", kwargs={"pk": created_b.data["id"]})
        self.assertEqual(self.client.get(b_detail_url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            self.client.patch(b_detail_url, {"price": "1.00"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(self.client.delete(b_detail_url).status_code, status.HTTP_403_FORBIDDEN)

        # Partner B tries to edit or delete Restaurant A's dish -> 403 Forbidden
        self.client.force_authenticate(user=self.partner_b)
        a_detail_url = reverse("partner_product_detail", kwargs={"pk": created_a.data["id"]})
        self.assertEqual(self.client.get(a_detail_url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            self.client.patch(a_detail_url, {"is_available": False}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(self.client.delete(a_detail_url).status_code, status.HTTP_403_FORBIDDEN)

        # Platform Admin CAN view and manage ALL restaurants' products
        self.client.force_authenticate(user=self.admin)
        admin_list = self.client.get(reverse("admin_product_list_create"))
        self.assertEqual(admin_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(admin_list.data), 2)

        admin_patch = self.client.patch(
            reverse("admin_product_detail", kwargs={"pk": created_b.data["id"]}),
            {"price": "249.00"},
            format="json",
        )
        self.assertEqual(admin_patch.status_code, status.HTTP_200_OK)

        # Customer cannot access partner or admin product endpoints
        self.client.force_authenticate(user=self.customer)
        self.assertEqual(
            self.client.get(reverse("partner_product_list_create")).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get(reverse("admin_product_list_create")).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_discount_validation_and_customer_sees_only_available_restaurant_items(self):
        self.client.force_authenticate(user=self.partner_a)
        bad_discount = self.client.post(
            reverse("partner_product_list_create"),
            {
                "category": self.cat_biryani.id,
                "name": "Veg Dum Biryani",
                "price": "250.00",
                "discounted_price": "299.00",
                "dietary_type": "VEG",
            },
            format="json",
        )
        self.assertEqual(bad_discount.status_code, status.HTTP_400_BAD_REQUEST)

        Product.objects.create(
            restaurant=self.rest_a,
            category=self.cat_biryani,
            name="Chicken Hyderabadi Biryani",
            price=Decimal("360.00"),
            discounted_price=Decimal("310.00"),
            dietary_type=Product.DietaryType.NON_VEG,
            is_available=True,
            is_bestseller=True,
        )
        Product.objects.create(
            restaurant=self.rest_a,
            category=self.cat_biryani,
            name="Unavailable Special",
            price=Decimal("240.00"),
            dietary_type=Product.DietaryType.VEG,
            is_available=False,
        )
        Product.objects.create(
            restaurant=self.rest_b,
            category=self.cat_biryani,
            name="Restaurant B Dish",
            price=Decimal("200.00"),
            dietary_type=Product.DietaryType.VEG,
            is_available=True,
        )

        # Customer selecting Restaurant A sees ONLY Restaurant A's available food items
        self.client.force_authenticate(user=self.customer)
        res_rest_a = self.client.get(
            reverse("product_list"),
            {"restaurant": self.rest_a.slug},
        )
        self.assertEqual(res_rest_a.status_code, status.HTTP_200_OK)
        self.assertEqual(res_rest_a.data["count"], 1)
        self.assertEqual(
            res_rest_a.data["results"][0]["name"],
            "Chicken Hyderabadi Biryani",
        )

    def test_dish_image_upload_returns_image_url(self):
        buf = BytesIO()
        Image.new("RGB", (20, 20), color=(240, 120, 40)).save(buf, format="PNG")
        buf.seek(0)
        uploaded = SimpleUploadedFile("dish.png", buf.read(), content_type="image/png")

        self.client.force_authenticate(user=self.partner_a)
        res = self.client.post(
            reverse("partner_product_list_create"),
            {
                "name": "Uploaded Photo Biryani",
                "price": "280.00",
                "dietary_type": "NON_VEG",
                "image": uploaded,
            },
            format="multipart",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(res.data["image"])
        self.assertIn("/media/products/", res.data["image"])

    def test_ai_menu_agent_explicit_and_template_prompts_scoped_to_partner(self):
        Category.objects.get_or_create(name="Desserts", defaults={"is_active": True})
        Category.objects.get_or_create(name="Beverages", defaults={"is_active": True})
        Category.objects.get_or_create(name="South Indian", defaults={"is_active": True})

        # Customer must be denied
        self.client.force_authenticate(user=self.customer)
        denied = self.client.post(
            reverse("partner_ai_menu_agent"),
            {"prompt": "Add 3 biryani dishes"},
            format="json",
        )
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        # Partner A uses explicit prompt with auto_save=True
        self.client.force_authenticate(user=self.partner_a)
        auto_res = self.client.post(
            reverse("partner_ai_menu_agent"),
            {
                "prompt": (
                    "Chicken Dum Biryani 320 offer 279, "
                    "Paneer 65 veg 220, "
                    "Irani Chai 45"
                ),
                "auto_save": True,
                "generate_images": True,
            },
            format="json",
        )
        self.assertEqual(auto_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(auto_res.data["saved_count"], 3)
        self.assertEqual(Product.objects.filter(restaurant=self.rest_a).count(), 3)
        self.assertEqual(Product.objects.filter(restaurant=self.rest_b).count(), 0)
        for item in auto_res.data["created_products"]:
            self.assertEqual(item["restaurant"], self.rest_a.id)
            self.assertTrue(item["image"])

        # Partner B generates preview and commits via /commit/
        self.client.force_authenticate(user=self.partner_b)
        preview_res = self.client.post(
            reverse("partner_ai_menu_agent"),
            {
                "prompt": "Create a vegetarian South Indian breakfast menu with 4 items",
                "auto_save": False,
            },
            format="json",
        )
        self.assertEqual(preview_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(preview_res.data["dishes"]), 4)
        self.assertTrue(
            all(d["dietary_type"] == "VEG" for d in preview_res.data["dishes"])
        )

        commit_res = self.client.post(
            reverse("partner_ai_menu_commit"),
            {
                "dishes": preview_res.data["dishes"],
                "generate_images": True,
            },
            format="json",
        )
        self.assertEqual(commit_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(commit_res.data["saved_count"], 4)
        self.assertEqual(Product.objects.filter(restaurant=self.rest_b).count(), 4)
        self.assertEqual(Product.objects.filter(restaurant=self.rest_a).count(), 3)
