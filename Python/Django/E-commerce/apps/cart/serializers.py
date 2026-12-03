from rest_framework import serializers

from apps.catalog.models import Product

from .models import Cart, CartItem


class CartProductSerializer(serializers.ModelSerializer):
    """Lightweight product representation embedded in cart items."""

    class Meta:
        model = Product
        fields = ("id", "name", "slug", "price", "stock", "image", "is_active")


class CartItemSerializer(serializers.ModelSerializer):
    """Serializer for reading CartItem lines with computed subtotal."""

    product = CartProductSerializer(read_only=True)
    subtotal = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )

    class Meta:
        model = CartItem
        fields = ("id", "product", "quantity", "subtotal", "added_at", "updated_at")


class CartItemAddSerializer(serializers.Serializer):
    """Input serializer for adding a product to the authenticated user's cart."""

    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, default=1)

    def validate_product_id(self, value: int) -> int:
        if not Product.objects.filter(
            pk=value, is_active=True, category__is_active=True
        ).exists():
            raise serializers.ValidationError("Active product not found.")
        return value


class CartItemUpdateSerializer(serializers.ModelSerializer):
    """Input serializer for updating the quantity of a CartItem."""

    class Meta:
        model = CartItem
        fields = ("quantity",)

    def validate_quantity(self, value: int) -> int:
        if value < 1:
            raise serializers.ValidationError("Quantity must be at least 1.")
        if self.instance and value > self.instance.product.stock:
            raise serializers.ValidationError(
                f"Only {self.instance.product.stock} unit(s) available in stock."
            )
        return value


class CartSerializer(serializers.ModelSerializer):
    """Serializer for the user's shopping cart and aggregated totals."""

    items = CartItemSerializer(many=True, read_only=True)
    total_items = serializers.IntegerField(read_only=True)
    total_amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )

    class Meta:
        model = Cart
        fields = ("id", "items", "total_items", "total_amount", "updated_at")
