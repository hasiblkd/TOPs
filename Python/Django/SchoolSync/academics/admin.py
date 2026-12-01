from django.contrib import admin
from .models import AcademicSession, ClassSubject, GradingRule, SchoolClass, Section, StudyMaterial, Subject

admin.site.register(AcademicSession)
admin.site.register(SchoolClass)
admin.site.register(Section)
admin.site.register(Subject)
admin.site.register(ClassSubject)
admin.site.register(GradingRule)
admin.site.register(StudyMaterial)
