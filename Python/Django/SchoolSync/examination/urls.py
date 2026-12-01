from django.urls import path
from . import views

app_name = "examination"

urlpatterns = [
    path("", views.ExamListView.as_view(), name="list"),
    path("add/", views.ExamCreateView.as_view(), name="add"),
    path("subjects/add/", views.ExamSubjectCreateView.as_view(), name="subject_add"),
    path("questions/add/", views.QuestionCreateView.as_view(), name="question_add"),
    path("marks/<int:exam_subject_id>/", views.MarksEntryView.as_view(), name="marks_entry"),
    path("results/", views.ResultsListView.as_view(), name="results"),
    path("marksheet/<int:student_id>/pdf/", views.MarksheetPDFView.as_view(), name="marksheet_pdf"),
    path("online/<int:exam_subject_id>/", views.TakeOnlineExamView.as_view(), name="online_exam"),
]
