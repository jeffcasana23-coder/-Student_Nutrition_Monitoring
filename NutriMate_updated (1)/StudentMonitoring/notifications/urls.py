from django.urls import path

from notifications import views

app_name = 'notifications'

urlpatterns = [
    path('', views.notification_center, name='center'),
    path('settings/', views.reminder_settings, name='settings'),
]
