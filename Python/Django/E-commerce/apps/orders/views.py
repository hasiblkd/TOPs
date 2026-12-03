from decimal import Decimal

from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import ShippingAddress
from apps.cart.models import Cart
from apps.catalog.models import Product

from .models import Order, OrderItem
from .serializers import (
    CheckoutSerializer,
    OrderSerializer,
    OrderStatusUpdateSerializer,
)


@extend_schema(tags=["Orders"])
class OrderCheckoutView(APIView):
    """Convert the authenticated user's cart into a PENDING order."""

    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = CheckoutSerializer

    @transaction.atomic
    def post(self, request):
        serializer = self.serializer_class(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)

        address = get_object_or_404(
            ShippingAddress,
            pk=serializer.validated_data["address_id"],
            user=request.user,
        )

        cart = Cart.objects.filter(user=request.user).first()
        if not cart or not cart.items.exists():
            return Response(
                {"detail": "Your cart is empty."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cart_items = list(cart.items.select_related("product__category"))
        product_ids = [item.product_id for item in cart_items]
        locked_products = {
            p.id: p
            for p in Product.objects.select_for_update().filter(id__in=product_ids)
        }

        total_amount = Decimal("0.00")
        order_items_to_create = []

        for item in cart_items:
            product = locked_products.get(item.product_id)
            if not product or not product.is_active or not product.category.is_active:
                return Response(
                    {"detail": f"Product '{item.product.name}' is no longer available."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if item.quantity > product.stock:
                return Response(
                    {
                        "detail": (
                            f"Insufficient stock for '{product.name}'. "
                            f"Available: {product.stock}, requested: {item.quantity}."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            total_amount += product.price * item.quantity
            order_items_to_create.append(
                OrderItem(
                    product=product,
                    product_name=product.name,
                    unit_price=product.price,
                    quantity=item.quantity,
                )
            )

        order = Order.objects.create(
            user=request.user,
            status=Order.Status.PENDING,
            total_amount=total_amount,
            shipping_address_snapshot=address.to_snapshot(),
        )
        for order_item in order_items_to_create:
            order_item.order = order
        OrderItem.objects.bulk_create(order_items_to_create)

        created_order = Order.objects.prefetch_related("items").get(pk=order.pk)
        return Response(
            OrderSerializer(created_order).data,
            status=status.HTTP_201_CREATED,
        )


@extend_schema(tags=["Orders"])
class OrderListView(generics.ListAPIView):
    """List orders for the current user (or all orders for Admin)."""

    serializer_class = OrderSerializer
    permission_classes = (permissions.IsAuthenticated,)
    filterset_fields = ("status",)
    ordering_fields = ("created_at", "total_amount")

    def get_queryset(self):
        qs = Order.objects.select_related("user").prefetch_related("items")
        if self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)


@extend_schema(tags=["Orders"])
class OrderDetailView(generics.RetrieveAPIView):
    """Retrieve a single order by order_number (owner or Admin)."""

    serializer_class = OrderSerializer
    permission_classes = (permissions.IsAuthenticated,)
    lookup_field = "order_number"

    def get_queryset(self):
        qs = Order.objects.select_related("user").prefetch_related("items")
        if self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)


@extend_schema(tags=["Orders"])
class OrderCancelView(APIView):
    """Cancel a PENDING order owned by the user (or Admin)."""

    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, order_number: str):
        qs = Order.objects.all()
        if not request.user.is_staff:
            qs = qs.filter(user=request.user)
        order = get_object_or_404(qs, order_number=order_number)

        if order.status != Order.Status.PENDING:
            return Response(
                {"detail": f"Cannot cancel an order in '{order.status}' status."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        order.status = Order.Status.CANCELLED
        order.save(update_fields=["status", "updated_at"])
        return Response(OrderSerializer(order).data)


@extend_schema(tags=["Orders"])
class OrderStatusUpdateView(APIView):
    """Admin-only endpoint to update order fulfillment status."""

    permission_classes = (permissions.IsAdminUser,)
    serializer_class = OrderStatusUpdateSerializer

    def patch(self, request, order_number: str):
        order = get_object_or_404(Order, order_number=order_number)
        serializer = self.serializer_class(order, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(OrderSerializer(order).data)
