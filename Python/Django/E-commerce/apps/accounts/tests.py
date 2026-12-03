from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import ShippingAddress

User = get_user_model()


class AuthAndAccountsAPITests(APITestCase):
    """Verify JWT authentication, default User profile, and ShippingAddress CRUD."""

    def setUp(self):
        self.register_url = reverse("accounts:register")
        self.login_url = reverse("accounts:login")
        self.refresh_url = reverse("accounts:token-refresh")
        self.logout_url = reverse("accounts:logout")
        self.profile_url = reverse("accounts:profile")
        self.addresses_url = reverse("accounts:address-list")

        self.user_data = {
            "username": "alice",
            "email": "alice@example.com",
            "password": "StrongPassword!123",
            "password_confirm": "StrongPassword!123",
            "first_name": "Alice",
            "last_name": "Smith",
        }

    def test_register_returns_user_and_jwt_tokens(self):
        response = self.client.post(self.register_url, self.user_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"]["username"], "alice")
        self.assertIn("access", response.data["tokens"])
        self.assertIn("refresh", response.data["tokens"])

    def test_register_rejects_mismatched_passwords(self):
        payload = {**self.user_data, "password_confirm": "WrongPass!999"}
        response = self.client.post(self.register_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_refresh_and_logout_blacklist(self):
        User.objects.create_user(
            username="bob",
            email="bob@example.com",
            password="StrongPassword!123",
        )
        login_res = self.client.post(
            self.login_url,
            {"username": "bob", "password": "StrongPassword!123"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        access = login_res.data["access"]
        refresh = login_res.data["refresh"]

        # Refresh token works before logout
        refresh_res = self.client.post(
            self.refresh_url, {"refresh": refresh}, format="json"
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        new_refresh = refresh_res.data["refresh"]

        # Logout blacklists the current refresh token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        logout_res = self.client.post(
            self.logout_url, {"refresh": new_refresh}, format="json"
        )
        self.assertEqual(logout_res.status_code, status.HTTP_205_RESET_CONTENT)

        # Using blacklisted refresh token must fail
        retry_res = self.client.post(
            self.refresh_url, {"refresh": new_refresh}, format="json"
        )
        self.assertEqual(retry_res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_requires_auth_and_allows_update(self):
        unauth_res = self.client.get(self.profile_url)
        self.assertEqual(unauth_res.status_code, status.HTTP_401_UNAUTHORIZED)

        reg_res = self.client.post(self.register_url, self.user_data, format="json")
        access = reg_res.data["tokens"]["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

        patch_res = self.client.patch(
            self.profile_url, {"first_name": "Alicia"}, format="json"
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["first_name"], "Alicia")

    def test_shipping_address_crud_and_owner_isolation(self):
        user1 = User.objects.create_user(
            username="u1", email="u1@example.com", password="StrongPassword!123"
        )
        user2 = User.objects.create_user(
            username="u2", email="u2@example.com", password="StrongPassword!123"
        )
        addr1 = ShippingAddress.objects.create(
            user=user1,
            full_name="User One",
            phone="9999999999",
            address_line_1="123 Main St",
            city="Mumbai",
            state="MH",
            postal_code="400001",
            is_default=True,
        )

        # User2 logs in and cannot see or access User1's address
        login_res = self.client.post(
            self.login_url,
            {"username": "u2", "password": "StrongPassword!123"},
            format="json",
        )
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {login_res.data['access']}"
        )
        list_res = self.client.get(self.addresses_url)
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(list_res.data["count"], 0)

        detail_url = reverse("accounts:address-detail", args=[addr1.id])
        detail_res = self.client.get(detail_url)
        self.assertEqual(detail_res.status_code, status.HTTP_404_NOT_FOUND)

        # User2 creates two addresses; second default unsets first
        self.client.post(
            self.addresses_url,
            {
                "full_name": "User Two A",
                "phone": "8888888888",
                "address_line_1": "10 Park Ave",
                "city": "Delhi",
                "state": "DL",
                "postal_code": "110001",
                "is_default": True,
            },
            format="json",
        )
        self.client.post(
            self.addresses_url,
            {
                "full_name": "User Two B",
                "phone": "8888888888",
                "address_line_1": "20 Lake Rd",
                "city": "Pune",
                "state": "MH",
                "postal_code": "411001",
                "is_default": True,
            },
            format="json",
        )
        defaults = ShippingAddress.objects.filter(user=user2, is_default=True)
        self.assertEqual(defaults.count(), 1)
        self.assertEqual(defaults.first().full_name, "User Two B")
