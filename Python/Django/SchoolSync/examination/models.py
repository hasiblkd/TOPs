from decimal import Decimal
from django.conf import settings
from django.db import models
from academics.models import AcademicSession, GradingRule, SchoolClass, Subject
from student.models import Student
from utils.models import TimeStampedModel


class ExamCategory(TimeStampedModel):
    name = models.CharField(max_length=80, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Exam Categories"

    def __str__(self):
        return self.name


class Examination(TimeStampedModel):
    name = models.CharField(max_length=150)
    category = models.ForeignKey(
        ExamCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name="examinations"
    )
    academic_session = models.ForeignKey(
        AcademicSession, on_delete=models.PROTECT, related_name="examinations"
    )
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.CASCADE, related_name="examinations"
    )
    start_date = models.DateField()
    end_date = models.DateField()
    is_published = models.BooleanField(default=False)
    is_online = models.BooleanField(default=False)
    duration_minutes = models.PositiveIntegerField(default=30)

    class Meta:
        ordering = ("-start_date",)

    def __str__(self):
        return f"{self.name} ({self.school_class.name})"


class ExamSubject(TimeStampedModel):
    examination = models.ForeignKey(Examination, on_delete=models.CASCADE, related_name="exam_subjects")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="exam_subjects")
    exam_date = models.DateField()
    max_marks = models.DecimalField(max_digits=6, decimal_places=2, default=100)
    passing_marks = models.DecimalField(max_digits=6, decimal_places=2, default=35)

    class Meta:
        ordering = ("exam_date",)
        constraints = [
            models.UniqueConstraint(fields=["examination", "subject"], name="uniq_exam_subject")
        ]

    def __str__(self):
        return f"{self.examination.name} - {self.subject.name}"


class Marks(TimeStampedModel):
    exam_subject = models.ForeignKey(ExamSubject, on_delete=models.CASCADE, related_name="marks")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="marks")
    marks_obtained = models.DecimalField(max_digits=6, decimal_places=2)
    grade = models.CharField(max_length=5, blank=True)
    is_pass = models.BooleanField(default=True)
    remarks = models.CharField(max_length=200, blank=True)
    entered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        ordering = ("-created_at",)
        verbose_name_plural = "Marks"
        constraints = [
            models.UniqueConstraint(fields=["exam_subject", "student"], name="uniq_marks_exam_student")
        ]

    @property
    def percentage(self) -> Decimal:
        if not self.exam_subject.max_marks:
            return Decimal("0")
        return round((self.marks_obtained / self.exam_subject.max_marks) * Decimal("100"), 2)

    def compute_grade(self):
        pct = self.percentage
        self.is_pass = self.marks_obtained >= self.exam_subject.passing_marks
        rule = GradingRule.objects.filter(min_percentage__lte=pct, max_percentage__gte=pct).first()
        if rule:
            self.grade = rule.grade
            self.is_pass = self.is_pass and rule.is_passing
        else:
            if pct >= 90:
                self.grade = "A+"
            elif pct >= 80:
                self.grade = "A"
            elif pct >= 70:
                self.grade = "B"
            elif pct >= 60:
                self.grade = "C"
            elif pct >= 35:
                self.grade = "D"
            else:
                self.grade = "F"

    def save(self, *args, **kwargs):
        self.compute_grade()
        super().save(*args, **kwargs)


class Question(TimeStampedModel):
    class QuestionType(models.TextChoices):
        MCQ = "MCQ", "Multiple Choice"
        TRUE_FALSE = "TF", "True / False"
        DESCRIPTIVE = "DESC", "Descriptive"

    exam_subject = models.ForeignKey(ExamSubject, on_delete=models.CASCADE, related_name="questions")
    question_type = models.CharField(max_length=10, choices=QuestionType.choices, default=QuestionType.MCQ)
    text = models.TextField()
    options = models.JSONField(default=list, blank=True)
    correct_answer = models.CharField(max_length=255, blank=True)
    marks = models.DecimalField(max_digits=5, decimal_places=2, default=1)

    def __str__(self):
        return f"[{self.question_type}] {self.text[:60]}"


class OnlineExamAttempt(TimeStampedModel):
    exam_subject = models.ForeignKey(ExamSubject, on_delete=models.CASCADE, related_name="attempts")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="exam_attempts")
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    is_evaluated = models.BooleanField(default=False)

    class Meta:
        ordering = ("-started_at",)


class OnlineExamAnswer(TimeStampedModel):
    attempt = models.ForeignKey(OnlineExamAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    answer_text = models.TextField(blank=True)
    marks_awarded = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    is_correct = models.BooleanField(default=False)
