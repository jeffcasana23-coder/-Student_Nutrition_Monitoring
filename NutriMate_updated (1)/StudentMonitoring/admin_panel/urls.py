from django.urls import path

from admin_panel import views

app_name = 'admin_panel'

urlpatterns = [
    path('', views.user_list, name='user_list'),
    path('audit-trail/', views.audit_trail, name='audit_trail'),
    path('create/<str:role>/', views.user_create, name='user_create'),
    path('<int:pk>/edit/', views.user_edit, name='user_edit'),
    path('<int:pk>/toggle-active/', views.user_toggle_active, name='user_toggle_active'),
    path('<int:pk>/delete/', views.user_delete, name='user_delete'),
]
