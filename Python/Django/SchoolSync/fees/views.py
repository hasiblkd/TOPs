from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView
from accounts.models import Role
from audit_logs.services import log_action
from utils.export import simple_pdf_response
from utils.rbac import RoleRequiredMixin
from .forms import FeeDiscountForm, FeePaymentForm, FeeStructureForm
from .models import FeeDiscount, FeePayment, FeeStructure


class FeeListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF, Role.Code.STUDENT, Role.Code.PARENT)
    model = FeePayment
    template_name = "fees/list.html"
    context_object_name = "payments"
    paginate_by = 25

    def get_queryset(self):
        qs = FeePayment.objects.select_related("student__user", "fee_structure__school_class")
        user = self.request.user
        if user.has_role(Role.Code.STUDENT) and not user.has_any_role((Role.Code.PRINCIPAL, Role.Code.STAFF)):
            return qs.filter(student__user=user)
        if user.has_role(Role.Code.PARENT) and not user.has_any_role((Role.Code.PRINCIPAL, Role.Code.STAFF)):
            return qs.filter(student__parent_links__parent__user=user, student__parent_links__is_verified=True).distinct()
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["structures"] = FeeStructure.objects.select_related("school_class", "academic_session")
        ctx["discounts"] = FeeDiscount.objects.select_related("student__user")[:20]
        ctx["total_collected"] = FeePayment.objects.filter(status="PAID").aggregate(t=Sum("amount_paid"))["t"] or 0
        return ctx


class FeeStructureCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF)
    model = FeeStructure
    form_class = FeeStructureForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("fees:list")
    extra_context = {"page_title": "Create Fee Structure", "cancel_url": reverse_lazy("fees:list")}


class FeePaymentCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF, Role.Code.PARENT, Role.Code.STUDENT)
    model = FeePayment
    form_class = FeePaymentForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("fees:list")
    extra_context = {"page_title": "Record / Pay Fee", "cancel_url": reverse_lazy("fees:list")}

    def form_valid(self, form):
        form.instance.collected_by = self.request.user
        resp = super().form_valid(form)
        log_action(
            "FEE_PAYMENT",
            "FeePayment",
            self.object.id,
            new_value={"receipt": self.object.receipt_number, "amount": str(self.object.amount_paid)},
        )
        messages.success(self.request, f"Fee payment recorded. Receipt: {self.object.receipt_number}")
        return resp


class FeeDiscountCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL,)
    model = FeeDiscount
    form_class = FeeDiscountForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("fees:list")
    extra_context = {"page_title": "Add Fee Discount / Scholarship", "cancel_url": reverse_lazy("fees:list")}


class FeeReceiptPDFView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.STAFF, Role.Code.STUDENT, Role.Code.PARENT)

    def get(self, request, pk):
        p = get_object_or_404(FeePayment.objects.select_related("student__user", "fee_structure"), pk=pk)
        lines = [
            f"Receipt Number: {p.receipt_number}",
            f"Date: {p.payment_date.strftime('%Y-%m-%d')}",
            f"Student: {p.student.user.get_full_name()} ({p.student.student_id})",
            f"Fee Item: {p.fee_structure.title}",
            f"Amount Paid: {p.amount_paid}",
            f"Fine Paid: {p.fine_paid}",
            f"Discount Applied: {p.discount_applied}",
            f"Method: {p.get_payment_method_display()} | Status: {p.get_status_display()}",
            f"Transaction ID: {p.transaction_id or 'N/A'}",
        ]
        return simple_pdf_response(f"receipt_{p.receipt_number}.pdf", "Official Fee Receipt", lines)
