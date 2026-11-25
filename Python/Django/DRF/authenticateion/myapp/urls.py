from django.urls import path
from myapp.views import *


urlpatterns = [
    path("normal",normal_user),
    path("admin",admin_user),
    path("authrize",authorize_user)
]