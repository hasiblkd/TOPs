from django.shortcuts import render

from django.core.mail import send_mail
from django.http import HttpResponse

# Create your views here.


from django.core.mail import send_mail
from django.http import HttpResponse

def send_email(request):

    subject = "Welcome to Django"
    message = "Hello! This is my first email using Django."
    recipient_list = ["hasiblakdawala663@gmail.com"]

    send_mail(
        subject,
        message,
        None,
        recipient_list,
        fail_silently=False,
    )

    return HttpResponse("Email sent successfully!")
