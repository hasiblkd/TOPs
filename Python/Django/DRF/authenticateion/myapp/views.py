from django.shortcuts import render

from rest_framework.response import Response
from rest_framework.decorators import api_view,permission_classes
from rest_framework.permissions import AllowAny,IsAdminUser,IsAuthenticated

# Create your views here.
@api_view(['GET'])
@permission_classes([AllowAny])
def normal_user(request):
    return Response("Normal User....")

@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_user(request):
    return Response("Normal User....")

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def authorize_user(request):
    return Response("Normal User....")
