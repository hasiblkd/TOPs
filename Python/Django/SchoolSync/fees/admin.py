from django.contrib import admin
from .models import FeeDiscount, FeePayment, FeeStructure

admin.site.register(FeeStructure)
admin.site.register(FeeDiscount)
admin.site.register(FeePayment)
