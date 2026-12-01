from django.contrib import admin
from .models import Teacher, TeacherAttendance, TeacherLeave

admin.site.register(Teacher)
admin.site.register(TeacherAttendance)
admin.site.register(TeacherLeave)
