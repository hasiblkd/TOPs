from django.urls import path
from . import views

app_name = "discipline"

urlpatterns = [
    path("", views.DisciplineListView.as_view(), name="list"),
    path("add/", views.DisciplineCreateView.as_view(), name="add"),
]
