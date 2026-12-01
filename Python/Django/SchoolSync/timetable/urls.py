from django.urls import path
from . import views

app_name = "timetable"

urlpatterns = [
    path("", views.TimetableListView.as_view(), name="list"),
    path("add/", views.TimetableCreateView.as_view(), name="add"),
]
