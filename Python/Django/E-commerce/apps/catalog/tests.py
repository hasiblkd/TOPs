from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Product

User = get_user_model()


class CatalogAPITests(APITestCase):
    """Verify public catalog browsing, filtering, and Admin-only writes."""

    def setUp(self):
        self.customer = User.objects.create_user(
            username="cust", email="cust@example.com", password="StrongPassword!123"
        )
        self.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="StrongPassword!123",
            is_staff=True,
        )
        self.electronics = Category.objects.create(name="Electronics", is_active=True)
        self.hidden_cat = Category.objects.create(name="Hidden", is_active=False)

        self.phone = Product.objects.create(
            category=self.electronics,
            name="Smartphone X",
            sku="SKU-PH-01",
            price=Decimal("25000.00"),
            stock=10,
            is_active=True,
        )
        self.out_of_stock = Product.objects.create(
            category=self.electronics,
            name="Headphones Z",
            sku="SKU-HD-02",
            price=Decimal("2000.00"),
            stock=0,
            is_active=True,
        )
        self.inactive_prod = Product.objects.create(
            category=self.electronics,
            name="Draft Item",
            sku="SKU-DR-03",
            price=Decimal("500.00"),
            stock=5,
            is_active=False,
        )

    def test_public_lists_only_active_categories_and_products(self):
        cat_res = self.client.get(reverse("catalog:category-list"))
        self.assertEqual(cat_res.status_code, status.HTTP_200_OK)
        self.assertEqual(cat_res.data["count"], 1)

        prod_res = self.client.get(reverse("catalog:product-list"))
        self.assertEqual(prod_res.status_code, status.HTTP_200_OK)
        self.assertEqual(prod_res.data["count"], 2)

    def test_product_filtering_by_price_and_in_stock(self):
        res = self.client.get(
            reverse("catalog:product-list"),
            {"min_price": "5000", "in_stock": "true"},
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["sku"], "SKU-PH-01")

    def test_customer_cannot_create_product_but_admin_can(self):
        url = reverse("catalog:product-list")
        payload = {
            "category": self.electronics.id,
            "name": "Laptop Pro",
            "sku": "SKU-LP-01",
            "price": "75000.00",
            "stock": 4,
        }

        self.client.force_authenticate(user=self.customer)
        cust_res = self.client.post(url, payload, format="json")
        self.assertEqual(cust_res.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin)
        admin_res = self.client.post(url, payload, format="json")
        self.assertEqual(admin_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(admin_res.data["slug"], "laptop-pro")
