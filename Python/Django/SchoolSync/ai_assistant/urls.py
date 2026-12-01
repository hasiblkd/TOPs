from django.urls import path
from . import views

app_name = "ai_assistant"

urlpatterns = [
    path("query/", views.QueryView.as_view(), name="query"),
    path("tips/", views.TipsReportView.as_view(), name="tips_report"),
    path("tips/export/", views.TipsCSVExportView.as_view(), name="tips_export"),
    path("search/", views.PDFSearchView.as_view(), name="pdf_search"),
]
