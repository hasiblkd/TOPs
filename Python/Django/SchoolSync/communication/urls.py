from django.urls import path
from . import views

app_name = "communication"

urlpatterns = [
    path("", views.ChatHomeView.as_view(), name="home"),
    path("<int:conversation_id>/", views.ChatHomeView.as_view(), name="room"),
    path("start/", views.StartDirectChatView.as_view(), name="start"),
    path("<int:conversation_id>/send/", views.SendMessageHTTPView.as_view(), name="send"),
    path("report/<int:message_id>/", views.ReportMessageView.as_view(), name="report"),
]
