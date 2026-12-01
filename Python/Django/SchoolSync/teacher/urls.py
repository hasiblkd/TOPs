from django.urls import path
from . import views

app_name = "teacher"

urlpatterns = [
    path("dashboard/", views.TeacherDashboardView.as_view(), name="dashboard"),
    path("list/", views.TeacherListView.as_view(), name="list"),
    path("add/", views.TeacherCreateView.as_view(), name="add"),
    path("classes/", views.TeacherClassesView.as_view(), name="classes"),
    path("leaves/", views.TeacherLeaveView.as_view(), name="leaves"),
    path("leaves/<int:pk>/<str:decision>/", views.TeacherLeaveDecisionView.as_view(), name="leave_decision"),
]
