from django.urls import path
from . import views

app_name = "events"

urlpatterns = [
    path("", views.EventListView.as_view(), name="list"),
    path("add/", views.EventCreateView.as_view(), name="add"),
]
