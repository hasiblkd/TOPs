from django.urls import path
from . import views

app_name = "library"

urlpatterns = [
    path("", views.LibraryListView.as_view(), name="list"),
    path("books/add/", views.BookCreateView.as_view(), name="book_add"),
    path("issue/", views.BookIssueCreateView.as_view(), name="issue"),
    path("return/<int:pk>/", views.BookReturnView.as_view(), name="return_book"),
]
