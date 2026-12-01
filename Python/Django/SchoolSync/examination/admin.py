from django.contrib import admin
from .models import (
    ExamCategory,
    Examination,
    ExamSubject,
    Marks,
    OnlineExamAnswer,
    OnlineExamAttempt,
    Question,
)

admin.site.register(ExamCategory)
admin.site.register(Examination)
admin.site.register(ExamSubject)
admin.site.register(Marks)
admin.site.register(Question)
admin.site.register(OnlineExamAttempt)
admin.site.register(OnlineExamAnswer)
