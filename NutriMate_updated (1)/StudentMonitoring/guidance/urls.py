from django.urls import path

from . import views

app_name = 'guidance'

urlpatterns = [
    path('dashboard/', views.counselor_dashboard, name='dashboard'),
    path('students/', views.students_list, name='students'),
    path('students/<int:pk>/', views.student_detail, name='student_detail'),
    path('students/<int:pk>/note/', views.write_note, name='write_note'),
    path('consultations/', views.consultations_manage_view, name='consultations'),
    path('alerts/', views.health_alerts_view, name='health_alerts'),
]
