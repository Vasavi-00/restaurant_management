from datetime import time
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from addresses.models import Address
from menu.models import Category
from orders.models import Order, OrderItem
from products.models import Product
from restaurants.models import Restaurant


User = get_user_model()


class ReportsAndOpenAPITests(APITestCase):
    """Tests for Admin & Partner analytics reports, strict RBAC, and OpenAPI schema/docs."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username="rep_admin",
            email="rep_admin@example.com",
            password="StrongPassword123!",
            role=User.Role.ADMIN,
        )
        self.partner_a = User.objects.create_user(
            username="rep_partner_a",
            email="rep_pa@example.com",
            password="StrongPassword123!",
            role=User.Role.RESTAURANT,
        )
        self.partner_b = User.objects.create_user(
            username="rep_partner_b",
            email="rep_pb@example.com",
            password="StrongPassword123!",
            role=User.Role.RESTAURANT,
        )
        self.customer = User.objects.create_user(
            username="rep_cust",
            email="rep_cust@example.com",
            password="StrongPassword123!",
            role=User.Role.CUSTOMER,
        )

        self.rest_a = Restaurant.objects.create(
            name="Partner A Kitchen",
            cuisine_types="Biryani",
            address="1 Main",
            area="Indiranagar",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560038",
            contact_number="9888877777",
            email="pa@example.com",
            opening_time=time(9, 0),
            closing_time=time(23, 0),
            commission_percentage=Decimal("20.00"),
            owner=self.partner_a,
            approval_status=Restaurant.ApprovalStatus.APPROVED,
        )
        self.rest_b = Restaurant.objects.create(
            name="Partner B Bistro",
            cuisine_types="Pizza",
            address="2 Main",
            area="Koramangala",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560034",
            contact_number="9777766666",
            email="pb@example.com",
            opening_time=time(9, 0),
            closing_time=time(23, 0),
            commission_percentage=Decimal("10.00"),
            owner=self.partner_b,
            approval_status=Restaurant.ApprovalStatus.APPROVED,
        )

        cat = Category.objects.create(name="Main Course", is_active=True)
        prod_a = Product.objects.create(
            restaurant=self.rest_a,
            category=cat,
            name="Special Biryani",
            price=Decimal("400.00"),
        )
        prod_b = Product.objects.create(
            restaurant=self.rest_b,
            category=cat,
            name="Margherita",
            price=Decimal("200.00"),
        )

        addr = Address.objects.create(
            user=self.customer,
            label="HOME",
            full_name="Cust",
            phone="9876543210",
            house_number="1",
            street="Street",
            area="Indiranagar",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560038",
        )

        order_a = Order.objects.create(
            customer=self.customer,
            restaurant=self.rest_a,
            delivery_address=addr,
            delivery_address_snapshot={"formatted_address": addr.formatted_address},
            subtotal=Decimal("400.00"),
            delivery_fee=Decimal("30.00"),
            tax_amount=Decimal("20.00"),
            platform_fee=Decimal("5.00"),
            final_total=Decimal("455.00"),
            status=Order.Status.DELIVERED,
        )
        OrderItem.objects.create(
            order=order_a,
            product=prod_a,
            product_name_snapshot=prod_a.name,
            unit_price_snapshot=prod_a.price,
            quantity=1,
            item_subtotal=prod_a.price,
        )

        order_b = Order.objects.create(
            customer=self.customer,
            restaurant=self.rest_b,
            delivery_address=addr,
            delivery_address_snapshot={"formatted_address": addr.formatted_address},
            subtotal=Decimal("200.00"),
            delivery_fee=Decimal("30.00"),
            tax_amount=Decimal("10.00"),
            platform_fee=Decimal("5.00"),
            final_total=Decimal("245.00"),
            status=Order.Status.DELIVERED,
        )
        OrderItem.objects.create(
            order=order_b,
            product=prod_b,
            product_name_snapshot=prod_b.name,
            unit_price_snapshot=prod_b.price,
            quantity=1,
            item_subtotal=prod_b.price,
        )

    def test_admin_and_partner_reports_and_rbac(self):
        # Customer is denied both reports
        self.client.force_authenticate(user=self.customer)
        self.assertEqual(
            self.client.get(reverse("admin_reports_overview")).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get(reverse("partner_reports_overview")).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Partner A sees ONLY Partner A's 400.00 sales, 20% commission = 80.00, net = 320.00
        self.client.force_authenticate(user=self.partner_a)
        p_res = self.client.get(reverse("partner_reports_overview"))
        self.assertEqual(p_res.status_code, status.HTTP_200_OK)
        self.assertEqual(p_res.data["kpis"]["gross_sales"], "400.00")
        self.assertEqual(p_res.data["kpis"]["platform_commission"], "80.00")
        self.assertEqual(p_res.data["kpis"]["net_payout"], "320.00")
        self.assertEqual(len(p_res.data["best_selling_products"]), 1)
        self.assertEqual(p_res.data["best_selling_products"][0]["name"], "Special Biryani")

        # Partner A is denied Admin report
        self.assertEqual(
            self.client.get(reverse("admin_reports_overview")).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Platform Admin sees combined marketplace metrics (455 + 245 = 700.00 sales; 80 + 20 = 100.00 commission)
        self.client.force_authenticate(user=self.admin)
        a_res = self.client.get(reverse("admin_reports_overview"))
        self.assertEqual(a_res.status_code, status.HTTP_200_OK)
        self.assertEqual(a_res.data["kpis"]["total_sales"], "700.00")
        self.assertEqual(a_res.data["kpis"]["estimated_commission"], "100.00")
        self.assertEqual(a_res.data["kpis"]["completed_orders"], 2)
        self.assertEqual(len(a_res.data["sales_trend"]), 7)

    def test_openapi_schema_and_swagger_docs_endpoints(self):
        schema_res = self.client.get(reverse("api_schema"))
        self.assertEqual(schema_res.status_code, status.HTTP_200_OK)
        self.assertEqual(schema_res.data["openapi"], "3.0.3")
        self.assertIn("/api/orders/checkout/", schema_res.data["paths"])
        self.assertIn("/api/delivery/dashboard/", schema_res.data["paths"])

        docs_res = self.client.get(reverse("api_docs"))
        self.assertEqual(docs_res.status_code, status.HTTP_200_OK)
        self.assertIn("SwaggerUIBundle", docs_res.content.decode("utf-8"))
