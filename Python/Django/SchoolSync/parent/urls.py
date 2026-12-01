from django.urls import path
from . import views

app_name = "parent"

urlpatterns = [
    path("dashboard/", views.ParentDashboardView.as_view(), name="dashboard"),
    path("list/", views.ParentListView.as_view(), name="list"),
    path("add/", views.ParentCreateView.as_view(), name="add"),
    path("link/", views.ParentLinkStudentView.as_view(), name="link"),
    path("link/<int:pk>/verify/", views.ParentVerifyLinkView.as_view(), name="verify_link"),
]
