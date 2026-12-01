from django.urls import path
from . import views

app_name = "assignment"

urlpatterns = [
    path("", views.AssignmentListView.as_view(), name="list"),
    path("add/", views.AssignmentCreateView.as_view(), name="add"),
    path("<int:pk>/", views.AssignmentDetailSubmitView.as_view(), name="detail"),
]
