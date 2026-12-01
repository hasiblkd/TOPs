from django.contrib import admin
from .models import Bus, Driver, Route, StudentTransportAllocation

admin.site.register(Driver)
admin.site.register(Bus)
admin.site.register(Route)
admin.site.register(StudentTransportAllocation)
