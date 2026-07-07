from django.urls import include, path
from django.views.generic.base import RedirectView

from nutrition import views as nutrition_views
from recommendations import views as recommendation_views
from students import views as student_views

from . import views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('login/', RedirectView.as_view(pattern_name='accounts:login', permanent=False), name='login'),
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('student/profile/', student_views.student_profile, name='student_profile'),
    path('student/schedule/', student_views.student_schedule, name='student_schedule'),
    path('student/nutrition/', nutrition_views.nutrition_tracking, name='nutrition_tracking'),
    path('student/recommendations/', recommendation_views.recommendations, name='recommendations'),
    path('student/food-recognition/', include('ai_services.urls')),
    path('student/devices/', include('bluetooth.urls')),
    path('notifications/', include('notifications.urls')),
    path('reports/', include('reports.urls')),
    path('assistant/', include('assistant.urls')),
    path('admin/users/', include('admin_panel.urls')),
]
