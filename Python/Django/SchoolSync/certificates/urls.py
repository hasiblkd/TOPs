from django.urls import path
from . import views

app_name = "certificates"

urlpatterns = [
    path("", views.CertificateListView.as_view(), name="list"),
    path("add/", views.CertificateCreateView.as_view(), name="add"),
    path("<int:pk>/pdf/", views.CertificatePDFView.as_view(), name="pdf"),
]
