from django.contrib import admin
from .models import AIQueryLog, PDFDocument, UploadedFile

admin.site.register(UploadedFile)
admin.site.register(PDFDocument)
admin.site.register(AIQueryLog)
