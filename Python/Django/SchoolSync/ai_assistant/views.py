import json
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import JsonResponse
from django.utils import timezone
from django.views import View
from django.views.generic import ListView
from utils.export import csv_response
from utils.pdf_extractor import extract_text_from_pdf
from .models import AIQueryLog, PDFDocument, UploadedFile
from .services import generate_study_answer


class QueryView(LoginRequiredMixin, View):
    """AJAX endpoint supporting JSON or multipart PDF upload, tags, and per-user daily limits."""

    def post(self, request):
        content_type = request.content_type or ""
        if "application/json" in content_type:
            try:
                body = json.loads(request.body.decode("utf-8") or "{}")
            except json.JSONDecodeError:
                body = {}
            prompt = (body.get("prompt") or "").strip()
            tags = (body.get("tags") or "").strip()
            pdf_file = None
        else:
            prompt = (request.POST.get("prompt") or "").strip()
            tags = (request.POST.get("tags") or "").strip()
            pdf_file = request.FILES.get("file")

        if not prompt:
            return JsonResponse({"error": "Please enter a question."}, status=400)

        # Enforce per-user daily AI query limit (0 = unlimited)
        daily_limit = getattr(request.user, "ai_daily_limit", 20)
        if daily_limit > 0:
            today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_count = AIQueryLog.objects.filter(user=request.user, created_at__gte=today_start).count()
            if today_count >= daily_limit:
                return JsonResponse(
                    {"error": f"Daily AI query limit reached ({daily_limit}/day). Adjust in Profile if permitted."},
                    status=429,
                )

        uploaded_obj = None
        extracted_text = ""
        if pdf_file:
            if not pdf_file.name.lower().endswith(".pdf"):
                return JsonResponse({"error": "Only PDF files are supported."}, status=400)
            uploaded_obj = UploadedFile.objects.create(
                user=request.user,
                file=pdf_file,
                description=prompt[:200],
            )
            extracted_text = extract_text_from_pdf(uploaded_obj.file)
            PDFDocument.objects.create(
                user=request.user,
                uploaded_file=uploaded_obj,
                title=pdf_file.name,
                file=uploaded_obj.file,
                extracted_text=extracted_text,
            )

        answer = generate_study_answer(prompt, extracted_text=extracted_text, tags=tags)
        log = AIQueryLog.objects.create(
            user=request.user,
            prompt=prompt,
            response=answer,
            tags=tags,
            uploaded_file=uploaded_obj,
        )
        return JsonResponse(
            {
                "id": log.id,
                "response": answer,
                "tags": log.tags,
                "extracted_chars": len(extracted_text),
            }
        )


class TipsReportView(LoginRequiredMixin, ListView):
    model = AIQueryLog
    template_name = "ai_assistant/tips_report.html"
    context_object_name = "logs"
    paginate_by = 15

    def get_queryset(self):
        qs = AIQueryLog.objects.filter(user=self.request.user)
        tag = self.request.GET.get("tag", "").strip()
        q = self.request.GET.get("q", "").strip()
        if tag:
            qs = qs.filter(tags__icontains=tag)
        if q:
            qs = qs.filter(Q(prompt__icontains=q) | Q(response__icontains=q))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        all_tags = set()
        for t in AIQueryLog.objects.filter(user=self.request.user).values_list("tags", flat=True):
            for part in (t or "").split(","):
                if part.strip():
                    all_tags.add(part.strip())
        ctx["available_tags"] = sorted(all_tags)
        ctx["selected_tag"] = self.request.GET.get("tag", "").strip()
        return ctx


class TipsCSVExportView(LoginRequiredMixin, View):
    def get(self, request):
        qs = AIQueryLog.objects.filter(user=request.user).order_by("-created_at")
        tag = request.GET.get("tag", "").strip()
        if tag:
            qs = qs.filter(tags__icontains=tag)
        rows = [
            [
                item.created_at.strftime("%Y-%m-%d %H:%M"),
                item.tags,
                item.prompt,
                item.response,
            ]
            for item in qs
        ]
        return csv_response("ai_study_tips.csv", ["Timestamp", "Tags", "Prompt", "Response"], rows)


class PDFSearchView(LoginRequiredMixin, ListView):
    model = PDFDocument
    template_name = "ai_assistant/pdf_search.html"
    context_object_name = "documents"
    paginate_by = 15

    def get_queryset(self):
        qs = PDFDocument.objects.filter(user=self.request.user)
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(extracted_text__icontains=q))
        return qs
