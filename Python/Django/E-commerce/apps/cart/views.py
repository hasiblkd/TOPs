from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import Product

from .models import Cart, CartItem
from .serializers import (
    CartItemAddSerializer,
    CartItemUpdateSerializer,
    CartSerializer,
)


def get_or_create_user_cart(user) -> Cart:
    """Return the user's Cart with prefetched items/products."""
    cart, _ = Cart.objects.get_or_create(user=user)
    return Cart.objects.prefetch_related("items__product").get(pk=cart.pk)


@extend_schema(tags=["Cart"])
class CartDetailView(APIView):
    """Retrieve the authenticated user's cart summary."""

    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = CartSerializer

    def get(self, request):
        cart = get_or_create_user_cart(request.user)
        return Response(CartSerializer(cart).data)


@extend_schema(tags=["Cart"])
class CartItemAddView(APIView):
    """Add a product to the cart or increment quantity if already present."""

    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = CartItemAddSerializer

    @transaction.atomic
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        product = get_object_or_404(
            Product,
            pk=serializer.validated_data["product_id"],
            is_active=True,
            category__is_active=True,
        )
        quantity = serializer.validated_data["quantity"]
        cart, _ = Cart.objects.get_or_create(user=request.user)

        cart_item, created = CartItem.objects.select_for_update().get_or_create(
            cart=cart,
            product=product,
            defaults={"quantity": quantity},
        )
        new_quantity = quantity if created else cart_item.quantity + quantity
        if new_quantity > product.stock:
            return Response(
                {
                    "detail": (
                        f"Requested total quantity ({new_quantity}) exceeds "
                        f"available stock ({product.stock})."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not created:
            cart_item.quantity = new_quantity
            cart_item.save(update_fields=["quantity", "updated_at"])

        refreshed_cart = get_or_create_user_cart(request.user)
        return Response(
            CartSerializer(refreshed_cart).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


@extend_schema(tags=["Cart"])
class CartItemDetailView(APIView):
    """Update quantity or remove a specific item from the authenticated user's cart."""

    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = CartItemUpdateSerializer

    def _get_item(self, request, item_id: int) -> CartItem:
        return get_object_or_404(
            CartItem.objects.select_related("product", "cart"),
            pk=item_id,
            cart__user=request.user,
        )

    def patch(self, request, item_id: int):
        cart_item = self._get_item(request, item_id)
        serializer = self.serializer_class(
            cart_item, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        refreshed_cart = get_or_create_user_cart(request.user)
        return Response(CartSerializer(refreshed_cart).data)

    def delete(self, request, item_id: int):
        cart_item = self._get_item(request, item_id)
        cart_item.delete()
        refreshed_cart = get_or_create_user_cart(request.user)
        return Response(CartSerializer(refreshed_cart).data)


@extend_schema(tags=["Cart"])
class CartClearView(APIView):
    """Remove all items from the authenticated user's cart."""

    permission_classes = (permissions.IsAuthenticated,)

    def delete(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart.items.all().delete()
        refreshed_cart = get_or_create_user_cart(request.user)
        return Response(CartSerializer(refreshed_cart).data)
