from django.urls import path
from . import views

app_name = "complaints"

urlpatterns = [
    path("", views.ComplaintListView.as_view(), name="list"),
    path("add/", views.ComplaintCreateView.as_view(), name="add"),
    path("<int:pk>/resolve/", views.ComplaintResolveView.as_view(), name="resolve"),
    path("emergency-contacts/", views.EmergencyContactsView.as_view(), name="emergency_contacts"),
]
