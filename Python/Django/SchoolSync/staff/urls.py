from django.urls import path
from . import views

app_name = "staff"

urlpatterns = [
    path("dashboard/", views.StaffDashboardView.as_view(), name="dashboard"),
    path("list/", views.StaffListView.as_view(), name="list"),
    path("add/", views.StaffCreateView.as_view(), name="add"),
    path("leaves/", views.StaffLeaveView.as_view(), name="leaves"),
    path("duties/", views.StaffDutyView.as_view(), name="duties"),
]
