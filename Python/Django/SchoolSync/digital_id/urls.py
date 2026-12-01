from django.urls import path
from . import views

app_name = "digital_id"

urlpatterns = [
    path("", views.DigitalIDCardView.as_view(), name="my_card"),
    path("<int:user_id>/", views.DigitalIDCardView.as_view(), name="user_card"),
]
