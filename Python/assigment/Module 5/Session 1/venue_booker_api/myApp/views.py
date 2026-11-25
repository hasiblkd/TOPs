from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from myApp.serializers import *

from django.contrib.auth.models import User
# Create your views here.

class CityListView(APIView):
    def get(self, request):
        cities = [
            {
                "name": "Surat",
                "state": "Gujarat",
                "venue_count": 12
            },
            {
                "name": "Ahmedabad",
                "state": "Gujarat",
                "venue_count": 18
            },
            {
                "name": "Mumbai",
                "state": "Maharashtra",
                "venue_count": 30
            },
            {
                "name": "Jaipur",
                "state": "Rajasthan",
                "venue_count": 8
            },
            {
                "name": "Delhi",
                "state": "Delhi",
                "venue_count": 25
            },
            {
                "name": "Bengaluru",
                "state": "Karnataka",
                "venue_count": 15
            }
        ]

        serializer=CitySerializer(cities,many=True)
        return Response(serializer.data)

class OrganiserListview(APIView):
    def get(self,Request):
        organisers=User.objects.filter(username__in=[
            'Hasib Org',
            'Dipesh Org',
            'Purve Org'
        ]).order_by('id')
        serializer=OrganiserSerializer(organisers,many=True)
        return Response(serializer.data)