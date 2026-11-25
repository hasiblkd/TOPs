from django.db import models
from django.contrib.auth.models import AbstractUser
from myApp.manager import *

# Create your models here.

class Roles(models.Model):
    name=models.CharField(max_length=20)

class CustomUser(AbstractUser):
    role=models.ForeignKey(Roles,on_delete=models.CASCADE,null=True)
    phone=models.CharField(max_length=20,unique=True)

    username=None

    USERNAME_FIELD="phone"
    REQUIRED_FIELDS=[]

    objects=UserManager()
    