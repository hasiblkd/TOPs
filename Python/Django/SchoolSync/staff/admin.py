from django.contrib import admin
from .models import Staff, StaffAttendance, StaffDuty, StaffLeave

admin.site.register(Staff)
admin.site.register(StaffAttendance)
admin.site.register(StaffLeave)
admin.site.register(StaffDuty)
