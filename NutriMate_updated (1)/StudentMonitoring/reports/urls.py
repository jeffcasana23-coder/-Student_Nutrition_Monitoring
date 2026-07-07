from django.urls import path

from reports import views

urlpatterns = [
    path('', views.reports, name='reports'),
    path('export/bmi-pdf/', views.export_bmi_pdf, name='export_bmi_pdf'),
    path('export/food-log/', views.export_food_log_excel, name='export_food_log'),
]
