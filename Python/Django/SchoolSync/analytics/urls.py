from django.urls import path
from . import views

app_name = "analytics"

urlpatterns = [
    path("", views.PerformanceAnalyticsView.as_view(), name="dashboard"),
    path("api/summary/", views.AnalyticsSummaryAPIView.as_view(), name="api_summary"),
]
