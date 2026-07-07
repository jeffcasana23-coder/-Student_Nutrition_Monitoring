from django.urls import path

from bluetooth import views

app_name = 'bluetooth'

urlpatterns = [
    path('', views.devices_view, name='devices'),
    path('live-sync/', views.live_sync_view, name='live_sync'),
]
