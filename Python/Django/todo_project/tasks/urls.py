"""URL patterns for the tasks app."""

from django.urls import path
from . import views

app_name = 'tasks'

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('tasks/', views.task_list_view, {'scope': 'all'}, name='task_list'),
    path('my-day/', views.task_list_view, {'scope': 'today'}, name='my_day'),
    path('upcoming/', views.task_list_view, {'scope': 'upcoming'}, name='upcoming'),
    path('completed/', views.task_list_view, {'scope': 'completed'}, name='completed'),
    path('tasks/new/', views.task_create_view, name='task_create'),
    path('tasks/<int:pk>/', views.task_detail_view, name='task_detail'),
    path('tasks/<int:pk>/edit/', views.task_update_view, name='task_update'),
    path('tasks/<int:pk>/delete/', views.task_delete_view, name='task_delete'),
    path(
        'tasks/<int:pk>/toggle/',
        views.task_toggle_complete_view,
        name='task_toggle',
    ),
    path(
        'tasks/<int:pk>/priority/',
        views.task_change_priority_view,
        name='task_priority',
    ),
    path('categories/', views.category_list_view, name='category_list'),
    path(
        'categories/<int:pk>/edit/',
        views.category_update_view,
        name='category_update',
    ),
    path(
        'categories/<int:pk>/delete/',
        views.category_delete_view,
        name='category_delete',
    ),
]
