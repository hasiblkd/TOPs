from django.urls import path
from . import views

app_name = "attendance"

urlpatterns = [
    path("", views.AttendanceListView.as_view(), name="list"),
    path("mark/", views.BulkAttendanceView.as_view(), name="mark"),
    path("corrections/", views.AttendanceCorrectionView.as_view(), name="corrections"),
    path("corrections/<int:pk>/<str:action>/", views.AttendanceCorrectionDecisionView.as_view(), name="correction_decision"),
]
