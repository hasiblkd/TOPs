from django.urls import path
from . import views

app_name = "fees"

urlpatterns = [
    path("", views.FeeListView.as_view(), name="list"),
    path("structures/add/", views.FeeStructureCreateView.as_view(), name="structure_add"),
    path("pay/", views.FeePaymentCreateView.as_view(), name="pay"),
    path("discounts/add/", views.FeeDiscountCreateView.as_view(), name="discount_add"),
    path("receipt/<int:pk>/pdf/", views.FeeReceiptPDFView.as_view(), name="receipt_pdf"),
]
