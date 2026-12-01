from django.urls import path
from . import views

app_name = "academics"

urlpatterns = [
    path("", views.AcademicsOverviewView.as_view(), name="overview"),
    path("sessions/add/", views.SessionCreateView.as_view(), name="session_add"),
    path("classes/add/", views.ClassCreateView.as_view(), name="class_add"),
    path("sections/add/", views.SectionCreateView.as_view(), name="section_add"),
    path("subjects/add/", views.SubjectCreateView.as_view(), name="subject_add"),
    path("class-subjects/add/", views.ClassSubjectCreateView.as_view(), name="class_subject_add"),
    path("grading/add/", views.GradingRuleCreateView.as_view(), name="grading_add"),
    path("materials/", views.StudyMaterialListView.as_view(), name="materials"),
    path("materials/add/", views.StudyMaterialCreateView.as_view(), name="material_add"),
]
