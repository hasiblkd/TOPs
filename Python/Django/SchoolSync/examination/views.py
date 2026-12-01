import random
from decimal import Decimal
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, FormView, ListView
from accounts.models import Role
from audit_logs.services import log_action
from student.models import Student
from utils.export import simple_pdf_response
from utils.rbac import RoleRequiredMixin
from .forms import ExaminationForm, ExamSubjectForm, QuestionForm
from .models import Examination, ExamSubject, Marks, OnlineExamAnswer, OnlineExamAttempt, Question


class ExamListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STUDENT, Role.Code.PARENT)
    model = Examination
    template_name = "examination/list.html"
    context_object_name = "exams"

    def get_queryset(self):
        qs = Examination.objects.select_related("school_class", "academic_session", "category").prefetch_related("exam_subjects__subject")
        user = self.request.user
        if user.has_role(Role.Code.STUDENT) and hasattr(user, "student_profile") and user.student_profile.school_class:
            return qs.filter(school_class=user.student_profile.school_class)
        return qs


class ExamCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER)
    model = Examination
    form_class = ExaminationForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("examination:list")
    extra_context = {"page_title": "Create Examination", "cancel_url": reverse_lazy("examination:list")}


class ExamSubjectCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER)
    model = ExamSubject
    form_class = ExamSubjectForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("examination:list")
    extra_context = {"page_title": "Schedule Exam Subject", "cancel_url": reverse_lazy("examination:list")}


class QuestionCreateView(RoleRequiredMixin, FormView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER)
    form_class = QuestionForm
    template_name = "components/generic_form.html"
    success_url = reverse_lazy("examination:list")
    extra_context = {"page_title": "Add Online Exam Question", "cancel_url": reverse_lazy("examination:list")}

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Question added to question bank.")
        return super().form_valid(form)


class MarksEntryView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER)
    template_name = "examination/marks_entry.html"

    def get(self, request, exam_subject_id):
        exam_subject = get_object_or_404(ExamSubject.objects.select_related("examination__school_class", "subject"), pk=exam_subject_id)
        students = Student.objects.filter(school_class=exam_subject.examination.school_class, status="ACTIVE").select_related("user")
        existing = {m.student_id: m for m in Marks.objects.filter(exam_subject=exam_subject)}
        rows = [{"student": s, "mark": existing.get(s.id)} for s in students]
        return render(request, self.template_name, {"exam_subject": exam_subject, "rows": rows})

    def post(self, request, exam_subject_id):
        exam_subject = get_object_or_404(ExamSubject, pk=exam_subject_id)
        students = Student.objects.filter(school_class=exam_subject.examination.school_class, status="ACTIVE")
        for s in students:
            val = request.POST.get(f"marks_{s.id}", "").strip()
            remarks = request.POST.get(f"remarks_{s.id}", "").strip()
            if val != "":
                old_obj = Marks.objects.filter(exam_subject=exam_subject, student=s).first()
                old_val = str(old_obj.marks_obtained) if old_obj else None
                obj, _ = Marks.objects.update_or_create(
                    exam_subject=exam_subject,
                    student=s,
                    defaults={
                        "marks_obtained": Decimal(val),
                        "remarks": remarks,
                        "entered_by": request.user,
                    },
                )
                log_action("ENTER_MARKS", "Marks", obj.id, old_value=old_val, new_value=str(obj.marks_obtained))
        messages.success(request, "Marks saved and grades calculated.")
        return redirect("examination:list")


class ResultsListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STUDENT, Role.Code.PARENT)
    model = Marks
    template_name = "examination/results.html"
    context_object_name = "marks_list"
    paginate_by = 30

    def get_queryset(self):
        qs = Marks.objects.select_related("student__user", "exam_subject__examination", "exam_subject__subject")
        user = self.request.user
        if user.has_role(Role.Code.STUDENT) and not user.has_any_role((Role.Code.PRINCIPAL, Role.Code.TEACHER)):
            return qs.filter(student__user=user)
        if user.has_role(Role.Code.PARENT) and not user.has_any_role((Role.Code.PRINCIPAL, Role.Code.TEACHER)):
            return qs.filter(student__parent_links__parent__user=user, student__parent_links__is_verified=True).distinct()
        return qs


class MarksheetPDFView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.PRINCIPAL, Role.Code.TEACHER, Role.Code.STUDENT, Role.Code.PARENT)

    def get(self, request, student_id):
        student = get_object_or_404(Student.objects.select_related("user", "school_class"), pk=student_id)
        if request.user.has_role(Role.Code.STUDENT) and student.user != request.user:
            return redirect("examination:results")
        marks = Marks.objects.filter(student=student).select_related("exam_subject__examination", "exam_subject__subject")
        lines = [
            f"Student: {student.user.get_full_name()} ({student.student_id})",
            f"Class: {student.school_class.name if student.school_class else '-'} | Admission: {student.admission_number}",
            "------------------------------------------------------------------",
        ]
        for m in marks:
            lines.append(
                f"{m.exam_subject.examination.name} | {m.exam_subject.subject.name}: {m.marks_obtained}/{m.exam_subject.max_marks} ({m.percentage}%) Grade: {m.grade} [{'PASS' if m.is_pass else 'FAIL'}]"
            )
        return simple_pdf_response(f"marksheet_{student.student_id}.pdf", "Official Marksheet", lines)


class TakeOnlineExamView(RoleRequiredMixin, View):
    allowed_roles = (Role.Code.STUDENT,)
    template_name = "examination/online_exam.html"

    def get(self, request, exam_subject_id):
        exam_subject = get_object_or_404(ExamSubject.objects.select_related("examination", "subject"), pk=exam_subject_id)
        questions = list(exam_subject.questions.all())
        random.shuffle(questions)
        return render(
            request,
            self.template_name,
            {
                "exam_subject": exam_subject,
                "questions": questions,
                "duration_seconds": exam_subject.examination.duration_minutes * 60,
            },
        )

    def post(self, request, exam_subject_id):
        student = getattr(request.user, "student_profile", None)
        if not student:
            messages.error(request, "Student profile required.")
            return redirect("examination:list")
        exam_subject = get_object_or_404(ExamSubject, pk=exam_subject_id)
        attempt = OnlineExamAttempt.objects.create(exam_subject=exam_subject, student=student, submitted_at=timezone.now())
        total_score = Decimal("0")
        has_descriptive = False
        for q in exam_subject.questions.all():
            ans_text = request.POST.get(f"q_{q.id}", "").strip()
            is_correct = False
            awarded = Decimal("0")
            if q.question_type in (Question.QuestionType.MCQ, Question.QuestionType.TRUE_FALSE):
                if ans_text.lower() == (q.correct_answer or "").strip().lower():
                    is_correct = True
                    awarded = q.marks
                    total_score += awarded
            else:
                has_descriptive = True
            OnlineExamAnswer.objects.create(
                attempt=attempt, question=q, answer_text=ans_text, marks_awarded=awarded, is_correct=is_correct
            )
        attempt.score = total_score
        attempt.is_evaluated = not has_descriptive
        attempt.save(update_fields=["score", "is_evaluated", "updated_at"])
        if not has_descriptive:
            Marks.objects.update_or_create(
                exam_subject=exam_subject,
                student=student,
                defaults={"marks_obtained": total_score, "remarks": "Auto-evaluated online exam"},
            )
        messages.success(request, f"Online exam submitted! Score: {total_score}")
        return redirect("examination:results")
