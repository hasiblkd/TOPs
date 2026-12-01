from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.RoleRedirectView.as_view(), name="role_redirect"),
    path("login/", views.SchoolSyncLoginView.as_view(), name="login"),
    path("logout/", views.SchoolSyncLogoutView.as_view(), name="logout"),
    path("profile/", views.ProfileUpdateView.as_view(), name="profile"),
    path("login-history/", views.LoginHistoryListView.as_view(), name="login_history"),
    path("login-history/export/", views.LoginHistoryCSVView.as_view(), name="login_history_csv"),
    path("password-change/", views.SchoolSyncPasswordChangeView.as_view(), name="password_change"),
    path("password-change/done/", views.SchoolSyncPasswordChangeDoneView.as_view(), name="password_change_done"),
    path("password-reset/", views.SchoolSyncPasswordResetView.as_view(), name="password_reset"),
    path("password-reset/done/", views.SchoolSyncPasswordResetDoneView.as_view(), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", views.SchoolSyncPasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("reset/done/", views.SchoolSyncPasswordResetCompleteView.as_view(), name="password_reset_complete"),
]
