from django.urls import path
from . import views

app_name = "student"

urlpatterns = [
    path("dashboard/", views.StudentDashboardView.as_view(), name="dashboard"),
    path("list/", views.StudentListView.as_view(), name="list"),
    path("add/", views.StudentCreateView.as_view(), name="add"),
    path("<int:pk>/", views.StudentDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.StudentUpdateView.as_view(), name="edit"),
    path("<int:pk>/promote/", views.StudentPromoteView.as_view(), name="promote"),
]
