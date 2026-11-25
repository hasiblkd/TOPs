from django.urls import path
from .views import *

urlpatterns = [
    path('cities/', CityListView.as_view(), name='city-list'),
    path('organisers/',OrganiserListview.as_view(),name='organiser-list'
    ),

]