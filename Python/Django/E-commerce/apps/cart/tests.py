from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.catalog.models import Category, Product

User = get_user_model()


class CartAPITests(APITestCase):
    """Verify shopping cart add, update, stock validation, remove, and clear."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="shopper", email="shopper@example.com", password="StrongPassword!123"
        )
        self.other = User.objects.create_user(
            username="other", email="other@example.com", password="StrongPassword!123"
        )
        self.category = Category.objects.create(name="Books")
        self.product = Product.objects.create(
            category=self.category,
            name="Django Deep Dive",
            sku="BK-001",
            price=Decimal("499.00"),
            stock=3,
        )
        self.cart_url = reverse("cart:detail")
        self.add_url = reverse("cart:item-add")
        self.clear_url = reverse("cart:clear")

    def test_cart_add_update_and_stock_validation(self):
        self.client.force_authenticate(user=self.user)

        # Add 2 units
        res = self.client.post(
            self.add_url, {"product_id": self.product.id, "quantity": 2}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["total_items"], 2)
        self.assertEqual(Decimal(res.data["total_amount"]), Decimal("998.00"))

        # Adding 2 more exceeds stock (3)
        exceed_res = self.client.post(
            self.add_url, {"product_id": self.product.id, "quantity": 2}, format="json"
        )
        self.assertEqual(exceed_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Update item to 3
        item_id = res.data["items"][0]["id"]
        patch_res = self.client.patch(
            reverse("cart:item-detail", args=[item_id]),
            {"quantity": 3},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["total_items"], 3)

        # Other user cannot delete this item
        self.client.force_authenticate(user=self.other)
        other_del = self.client.delete(reverse("cart:item-detail", args=[item_id]))
        self.assertEqual(other_del.status_code, status.HTTP_404_NOT_FOUND)

        # Clear cart as owner
        self.client.force_authenticate(user=self.user)
        clear_res = self.client.delete(self.clear_url)
        self.assertEqual(clear_res.status_code, status.HTTP_200_OK)
        self.assertEqual(clear_res.data["total_items"], 0)
