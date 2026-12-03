from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import (
    LogoutView,
    RegisterView,
    ShippingAddressViewSet,
    UserProfileView,
)

app_name = "accounts"

router = DefaultRouter()
router.register("addresses", ShippingAddressViewSet, basename="address")

urlpatterns = [
    # Authentication (JWT + Default Django User)
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", TokenObtainPairView.as_view(), name="login"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    # User Profile & Shipping Addresses
    path("accounts/profile/", UserProfileView.as_view(), name="profile"),
    path("accounts/", include(router.urls)),
]
