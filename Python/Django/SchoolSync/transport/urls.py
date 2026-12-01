from django.urls import path
from . import views

app_name = "transport"

urlpatterns = [
    path("", views.TransportListView.as_view(), name="list"),
    path("buses/add/", views.BusCreateView.as_view(), name="bus_add"),
    path("routes/add/", views.RouteCreateView.as_view(), name="route_add"),
    path("allocations/add/", views.AllocationCreateView.as_view(), name="allocation_add"),
]
