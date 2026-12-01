from django.urls import path
from . import views

app_name = "admissions"

urlpatterns = [
    path("", views.AdmissionListView.as_view(), name="list"),
    path("apply/", views.AdmissionApplyView.as_view(), name="apply"),
    path("<int:pk>/<str:status>/", views.AdmissionDecisionView.as_view(), name="decision"),
]
