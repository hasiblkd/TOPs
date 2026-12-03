from rest_framework import serializers

from apps.accounts.models import ShippingAddress

from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    """Serializer for OrderItem line snapshots."""

    subtotal = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )

    class Meta:
        model = OrderItem
        fields = ("id", "product", "product_name", "unit_price", "quantity", "subtotal")


class OrderSerializer(serializers.ModelSerializer):
    """Read serializer for Orders including line items and shipping snapshot."""

    items = OrderItemSerializer(many=True, read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = Order
        fields = (
            "id",
            "order_number",
            "username",
            "status",
            "total_amount",
            "shipping_address_snapshot",
            "items",
            "created_at",
            "updated_at",
        )


class CheckoutSerializer(serializers.Serializer):
    """Input serializer for creating an Order from the user's cart."""

    address_id = serializers.IntegerField()

    def validate_address_id(self, value: int) -> int:
        user = self.context["request"].user
        if not ShippingAddress.objects.filter(pk=value, user=user).exists():
            raise serializers.ValidationError("Shipping address not found.")
        return value


class OrderStatusUpdateSerializer(serializers.ModelSerializer):
    """Admin serializer for updating order fulfillment status."""

    class Meta:
        model = Order
        fields = ("status",)

    def validate_status(self, value: str) -> str:
        allowed = {
            Order.Status.PROCESSING,
            Order.Status.SHIPPED,
            Order.Status.DELIVERED,
            Order.Status.CANCELLED,
        }
        if value not in allowed:
            raise serializers.ValidationError(
                f"Status must be one of: {', '.join(sorted(allowed))}."
            )
        return value
