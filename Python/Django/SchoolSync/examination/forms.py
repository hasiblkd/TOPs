from django import forms
from .models import ExamCategory, Examination, ExamSubject, Question


class ExaminationForm(forms.ModelForm):
    class Meta:
        model = Examination
        fields = ("name", "category", "academic_session", "school_class", "start_date", "end_date", "is_online", "duration_minutes", "is_published")
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "academic_session": forms.Select(attrs={"class": "form-select"}),
            "school_class": forms.Select(attrs={"class": "form-select"}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "is_online": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "duration_minutes": forms.NumberInput(attrs={"class": "form-control"}),
            "is_published": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class ExamSubjectForm(forms.ModelForm):
    class Meta:
        model = ExamSubject
        fields = ("examination", "subject", "exam_date", "max_marks", "passing_marks")
        widgets = {
            "examination": forms.Select(attrs={"class": "form-select"}),
            "subject": forms.Select(attrs={"class": "form-select"}),
            "exam_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "max_marks": forms.NumberInput(attrs={"class": "form-control"}),
            "passing_marks": forms.NumberInput(attrs={"class": "form-control"}),
        }


class QuestionForm(forms.Form):
    exam_subject = forms.ModelChoiceField(queryset=ExamSubject.objects.all(), widget=forms.Select(attrs={"class": "form-select"}))
    question_type = forms.ChoiceField(choices=Question.QuestionType.choices, widget=forms.Select(attrs={"class": "form-select"}))
    text = forms.CharField(widget=forms.Textarea(attrs={"class": "form-control", "rows": 3}))
    options_csv = forms.CharField(
        required=False,
        label="Options (comma separated, for MCQ)",
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Option A, Option B, Option C, Option D"}),
    )
    correct_answer = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    marks = forms.DecimalField(initial=1, widget=forms.NumberInput(attrs={"class": "form-control"}))

    def save(self):
        d = self.cleaned_data
        opts = [o.strip() for o in d.get("options_csv", "").split(",") if o.strip()]
        if d["question_type"] == Question.QuestionType.TRUE_FALSE and not opts:
            opts = ["True", "False"]
        return Question.objects.create(
            exam_subject=d["exam_subject"],
            question_type=d["question_type"],
            text=d["text"],
            options=opts,
            correct_answer=d.get("correct_answer", "").strip(),
            marks=d["marks"],
        )
