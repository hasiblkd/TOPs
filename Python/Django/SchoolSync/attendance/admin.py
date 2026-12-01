from django.contrib import admin
from .models import Attendance, AttendanceCorrection

admin.site.register(Attendance)
admin.site.register(AttendanceCorrection)
