import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


User = get_user_model()


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    REST_FRAMEWORK={
        "DEFAULT_AUTHENTICATION_CLASSES": [
            "rest_framework_simplejwt.authentication.JWTAuthentication",
        ],
        "DEFAULT_PERMISSION_CLASSES": [
            "rest_framework.permissions.IsAuthenticated",
        ],
        "DEFAULT_THROTTLE_CLASSES": [],
        "DEFAULT_THROTTLE_RATES": {
            "anon": "1000/minute",
            "user": "1000/minute",
            "auth": "1000/minute",
        },
    },
)
class AuthenticationAPITests(APITestCase):
    """End-to-end tests for accounts registration, JWT auth, blacklist, reset, and RBAC."""

    def setUp(self):
        cache.clear()
        self.register_url = reverse("register")
        self.login_url = reverse("login")
        self.refresh_url = reverse("token_refresh")
        self.logout_url = reverse("logout")
        self.profile_url = reverse("profile")
        self.change_password_url = reverse("change_password")
        self.password_reset_url = reverse("password_reset")
        self.password_reset_confirm_url = reverse("password_reset_confirm")
        self.admin_users_url = reverse("admin_user_list_create")

    def test_customer_registration_returns_tokens_and_forces_customer_role(self):
        payload = {
            "username": "alice",
            "email": "Alice@Example.com",
            "first_name": "Alice",
            "last_name": "Wonder",
            "phone": "9876543210",
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
            "role": "ADMIN",  # Must be ignored by public registration
        }
        response = self.client.post(self.register_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["role"], User.Role.CUSTOMER)
        self.assertEqual(response.data["user"]["email"], "alice@example.com")

    def test_login_with_username_email_and_inactive_user_blocked(self):
        user = User.objects.create_user(
            username="bob",
            email="bob@example.com",
            password="StrongPassword123!",
            role=User.Role.DELIVERY,
        )

        res_user = self.client.post(
            self.login_url,
            {"username": "bob", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(res_user.status_code, status.HTTP_200_OK)
        self.assertEqual(res_user.data["user"]["role"], User.Role.DELIVERY)

        res_email = self.client.post(
            self.login_url,
            {"username": "BOB@EXAMPLE.COM", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(res_email.status_code, status.HTTP_200_OK)
        self.assertIn("access", res_email.data)

        user.is_active = False
        user.save(update_fields=["is_active"])
        blocked = self.client.post(
            self.login_url,
            {"username": "bob", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(blocked.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_blacklists_refresh_token(self):
        User.objects.create_user(
            username="dave",
            email="dave@example.com",
            password="StrongPassword123!",
        )
        login_res = self.client.post(
            self.login_url,
            {"username": "dave", "password": "StrongPassword123!"},
            format="json",
        )
        access = login_res.data["access"]
        refresh = login_res.data["refresh"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        logout_res = self.client.post(
            self.logout_url,
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)

        # Attempting to refresh with blacklisted token must fail
        self.client.credentials()
        refresh_res = self.client.post(
            self.refresh_url,
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_retrieve_update_and_change_password(self):
        user = User.objects.create_user(
            username="carol",
            email="carol@example.com",
            password="StrongPassword123!",
            phone="1112223333",
        )
        login_res = self.client.post(
            self.login_url,
            {"username": "carol", "password": "StrongPassword123!"},
            format="json",
        )
        access = login_res.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

        profile_res = self.client.get(self.profile_url)
        self.assertEqual(profile_res.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_res.data["username"], "carol")

        patch_res = self.client.patch(
            self.profile_url,
            {"phone": "9998887777", "first_name": "Carol", "role": "ADMIN"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertEqual(user.phone, "9998887777")
        self.assertEqual(user.first_name, "Carol")
        self.assertEqual(user.role, User.Role.CUSTOMER)

        pw_res = self.client.post(
            self.change_password_url,
            {
                "old_password": "StrongPassword123!",
                "new_password": "NewStrongPassword456!",
                "confirm_password": "NewStrongPassword456!",
            },
            format="json",
        )
        self.assertEqual(pw_res.status_code, status.HTTP_200_OK)

        new_login = self.client.post(
            self.login_url,
            {"username": "carol", "password": "NewStrongPassword456!"},
            format="json",
        )
        self.assertEqual(new_login.status_code, status.HTTP_200_OK)

    def test_password_reset_workflow(self):
        User.objects.create_user(
            username="eve",
            email="eve@example.com",
            password="InitialPassword123!",
        )

        req_res = self.client.post(
            self.password_reset_url,
            {"email": "eve@example.com"},
            format="json",
        )
        self.assertEqual(req_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)

        match = re.search(r"uid=([^&\s]+)&token=([^\s]+)", mail.outbox[0].body)
        self.assertIsNotNone(match)
        uid, token = match.group(1), match.group(2)

        confirm_res = self.client.post(
            self.password_reset_confirm_url,
            {
                "uid": uid,
                "token": token,
                "new_password": "ResetPassword789!",
                "confirm_password": "ResetPassword789!",
            },
            format="json",
        )
        self.assertEqual(confirm_res.status_code, status.HTTP_200_OK)

        # Reusing the same token must fail
        reuse_res = self.client.post(
            self.password_reset_confirm_url,
            {
                "uid": uid,
                "token": token,
                "new_password": "AnotherPassword789!",
                "confirm_password": "AnotherPassword789!",
            },
            format="json",
        )
        self.assertEqual(reuse_res.status_code, status.HTTP_400_BAD_REQUEST)

        # New password works for login
        login_res = self.client.post(
            self.login_url,
            {"username": "eve", "password": "ResetPassword789!"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)

    def test_admin_user_management_permissions_and_self_disable_guard(self):
        customer = User.objects.create_user(
            username="cust1",
            email="cust1@example.com",
            password="StrongPassword123!",
            role=User.Role.CUSTOMER,
        )
        admin = User.objects.create_user(
            username="admin1",
            email="admin1@example.com",
            password="StrongPassword123!",
            role=User.Role.ADMIN,
        )

        self.client.force_authenticate(user=customer)
        denied = self.client.get(self.admin_users_url)
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=admin)
        create_res = self.client.post(
            self.admin_users_url,
            {
                "username": "driver1",
                "email": "driver1@example.com",
                "password": "StrongPassword123!",
                "role": User.Role.DELIVERY,
                "phone": "5551234567",
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_res.data["role"], User.Role.DELIVERY)

        # Admin cannot disable themselves
        self_disable_url = reverse("admin_user_detail", kwargs={"pk": admin.pk})
        self_disable_res = self.client.patch(
            self_disable_url,
            {"is_active": False},
            format="json",
        )
        self.assertEqual(self_disable_res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_partner_and_delivery_registration_and_online_toggle(self):
        partner_res = self.client.post(
            reverse("register_partner"),
            {
                "username": "chef_raj",
                "email": "raj@example.com",
                "phone": "9876543210",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
            },
            format="json",
        )
        self.assertEqual(partner_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(partner_res.data["user"]["role"], User.Role.RESTAURANT)

        delivery_res = self.client.post(
            reverse("register_delivery"),
            {
                "username": "rider_sam",
                "email": "sam@example.com",
                "phone": "9876500000",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
                "vehicle_type": "SCOOTER",
                "vehicle_number": "KA01AB1234",
            },
            format="json",
        )
        self.assertEqual(delivery_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(delivery_res.data["user"]["role"], User.Role.DELIVERY)
        self.assertEqual(
            delivery_res.data["user"]["delivery_profile"]["vehicle_type"],
            "SCOOTER",
        )
        self.assertFalse(delivery_res.data["user"]["delivery_profile"]["is_online"])
        self.assertEqual(
            delivery_res.data["user"]["delivery_profile"]["verification_status"],
            "PENDING",
        )

        # Unverified partner cannot go online directly via profile patch
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {delivery_res.data['access']}"
        )
        online_res = self.client.patch(
            reverse("delivery_profile"),
            {"is_online": True},
            format="json",
        )
        self.assertEqual(online_res.status_code, status.HTTP_200_OK)
        self.assertFalse(online_res.data["is_online"])
