from django.urls import path

from ai_services import views

urlpatterns = [
    path('', views.food_recognition, name='food_recognition'),
]
