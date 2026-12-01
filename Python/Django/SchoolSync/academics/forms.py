from django import forms
from .models import AcademicSession, ClassSubject, GradingRule, SchoolClass, Section, StudyMaterial, Subject


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "form-check-input"
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            else:
                field.widget.attrs["class"] = "form-control"


class AcademicSessionForm(StyledModelForm):
    class Meta:
        model = AcademicSession
        fields = ("name", "start_date", "end_date", "is_current")
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }


class SchoolClassForm(StyledModelForm):
    class Meta:
        model = SchoolClass
        fields = ("name", "code", "academic_session", "order")


class SectionForm(StyledModelForm):
    class Meta:
        model = Section
        fields = ("school_class", "name", "capacity", "class_teacher")


class SubjectForm(StyledModelForm):
    class Meta:
        model = Subject
        fields = ("name", "code", "description")


class ClassSubjectForm(StyledModelForm):
    class Meta:
        model = ClassSubject
        fields = ("school_class", "subject", "teacher")


class GradingRuleForm(StyledModelForm):
    class Meta:
        model = GradingRule
        fields = ("grade", "min_percentage", "max_percentage", "is_passing", "remarks")


class StudyMaterialForm(StyledModelForm):
    class Meta:
        model = StudyMaterial
        fields = ("title", "material_type", "school_class", "subject", "file", "description")
