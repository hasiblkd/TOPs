from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import ShippingAddress
from apps.cart.models import Cart, CartItem
from apps.catalog.models import Category, Product

from .models import Order

User = get_user_model()


class OrderAPITests(APITestCase):
    """Verify checkout from cart, owner isolation, cancellation, and admin status."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="buyer", email="buyer@example.com", password="StrongPassword!123"
        )
        self.other = User.objects.create_user(
            username="stranger", email="stranger@example.com", password="StrongPassword!123"
        )
        self.admin = User.objects.create_user(
            username="staff",
            email="staff@example.com",
            password="StrongPassword!123",
            is_staff=True,
        )
        self.address = ShippingAddress.objects.create(
            user=self.user,
            full_name="Buyer One",
            phone="9876543210",
            address_line_1="42 MG Road",
            city="Bengaluru",
            state="KA",
            postal_code="560001",
        )
        cat = Category.objects.create(name="Gadgets")
        self.product = Product.objects.create(
            category=cat,
            name="Wireless Mouse",
            sku="MS-100",
            price=Decimal("1200.00"),
            stock=5,
        )
        self.cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=self.cart, product=self.product, quantity=2)

    def test_checkout_creates_pending_order_and_snapshots(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.post(
            reverse("orders:checkout"),
            {"address_id": self.address.id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["status"], Order.Status.PENDING)
        self.assertEqual(Decimal(res.data["total_amount"]), Decimal("2400.00"))
        self.assertEqual(res.data["shipping_address_snapshot"]["city"], "Bengaluru")
        self.assertEqual(len(res.data["items"]), 1)

        order_number = res.data["order_number"]

        # Another user cannot view this order
        self.client.force_authenticate(user=self.other)
        other_res = self.client.get(reverse("orders:detail", args=[order_number]))
        self.assertEqual(other_res.status_code, status.HTTP_404_NOT_FOUND)

        # Admin can update status
        self.client.force_authenticate(user=self.admin)
        status_res = self.client.patch(
            reverse("orders:status-update", args=[order_number]),
            {"status": Order.Status.PROCESSING},
            format="json",
        )
        self.assertEqual(status_res.status_code, status.HTTP_200_OK)
        self.assertEqual(status_res.data["status"], Order.Status.PROCESSING)

        # Cannot cancel after leaving PENDING
        self.client.force_authenticate(user=self.user)
        cancel_res = self.client.post(reverse("orders:cancel", args=[order_number]))
        self.assertEqual(cancel_res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_customer_can_cancel_pending_order(self):
        self.client.force_authenticate(user=self.user)
        checkout_res = self.client.post(
            reverse("orders:checkout"),
            {"address_id": self.address.id},
            format="json",
        )
        order_number = checkout_res.data["order_number"]
        cancel_res = self.client.post(reverse("orders:cancel", args=[order_number]))
        self.assertEqual(cancel_res.status_code, status.HTTP_200_OK)
        self.assertEqual(cancel_res.data["status"], Order.Status.CANCELLED)

    def test_checkout_fails_when_cart_empty(self):
        self.client.force_authenticate(user=self.other)
        other_addr = ShippingAddress.objects.create(
            user=self.other,
            full_name="Other",
            phone="9000000000",
            address_line_1="1 Rd",
            city="Chennai",
            state="TN",
            postal_code="600001",
        )
        res = self.client.post(
            reverse("orders:checkout"),
            {"address_id": other_addr.id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
