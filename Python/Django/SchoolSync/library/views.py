from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, ListView
from accounts.models import Role
from utils.rbac import RoleRequiredMixin
from .models import Book, BookIssue


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ("title", "author", "category", "isbn", "total_copies", "available_copies")
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "author": forms.TextInput(attrs={"class": "form-control"}),
            "category": forms.TextInput(attrs={"class": "form-control"}),
            "isbn": forms.TextInput(attrs={"class": "form-control"}),
            "total_copies": forms.NumberInput(attrs={"class": "form-control"}),
            "available_copies": forms.NumberInput(attrs={"class": "form-control"}),
        }


class BookIssueForm(forms.ModelForm):
    class Meta:
        model = BookIssue
        fields = ("book", "borrower", "due_date")
        widgets = {
            "book": forms.Select(attrs={"class": "form-select"}),
            "borrower": forms.Select(attrs={"class": "form-select"}),
            "due_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        }


class LibraryListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF, Role.Code.TEACHER, Role.Code.STUDENT)
    model = Book
    template_name = "library/list.html"
    context_object_name = "books"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs = BookIssue.objects.select_related("book", "borrower")
        if self.request.user.has_role(Role.Code.STUDENT) and not self.request.user.has_any_role((Role.Code.PRINCIPAL, Role.Code.STAFF)):
            qs = qs.filter(borrower=self.request.user)
        ctx["issues"] = qs[:30]
        return ctx


class BookCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    model = Book
    form_class = BookForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("library:list")
    extra_context = {"page_title": "Add Library Book", "cancel_url": reverse_lazy("library:list")}


class BookIssueCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    model = BookIssue
    form_class = BookIssueForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("library:list")
    extra_context = {"page_title": "Issue Book", "cancel_url": reverse_lazy("library:list")}

    def form_valid(self, form):
        book = form.cleaned_data["book"]
        if book.available_copies < 1:
            form.add_error("book", "No copies available.")
            return self.form_invalid(form)
        book.available_copies -= 1
        book.save(update_fields=["available_copies"])
        messages.success(self.request, f"Issued '{book.title}'.")
        return super().form_valid(form)


class BookReturnView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)

    def post(self, request, pk):
        issue = get_object_or_404(BookIssue, pk=pk)
        if not issue.returned_at:
            today = timezone.now().date()
            issue.returned_at = today
            if today > issue.due_date:
                issue.fine_amount = (today - issue.due_date).days * 10
            issue.save(update_fields=["returned_at", "fine_amount", "updated_at"])
            issue.book.available_copies += 1
            issue.book.save(update_fields=["available_copies"])
            messages.success(request, "Book returned.")
        return redirect("library:list")
