from django.urls import path
from . import views

app_name = "principal"

urlpatterns = [
    path("dashboard/", views.PrincipalDashboardView.as_view(), name="dashboard"),
    path("users/", views.UserManagementView.as_view(), name="users"),
    path("users/<int:pk>/toggle/", views.UserToggleActiveView.as_view(), name="user_toggle"),
    path("settings/", views.SchoolSettingUpdateView.as_view(), name="settings"),
    path("reports/", views.CentralReportsView.as_view(), name="reports"),
    path("reports/export/<str:report_type>/<str:fmt>/", views.ExportReportView.as_view(), name="export_report"),
]
