from django.urls import path

from accounts import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.NutriMateLoginView.as_view(), name='login'),
    path('register/', views.register, name='register'),
    path('terms/', views.terms, name='terms'),

    path('logout/', views.NutriMateLogoutView.as_view(), name='logout'),
    path('face-login/', views.face_login, name='face_login'),
    path('face-register/', views.face_register, name='face_register'),
    path('password-reset/', views.NutriMatePasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/', views.NutriMatePasswordResetDoneView.as_view(), name='password_reset_done'),
    path(
        'password-reset/confirm/<uidb64>/<token>/',
        views.NutriMatePasswordResetConfirmView.as_view(),
        name='password_reset_confirm',
    ),
    path(
        'password-reset/complete/',
        views.NutriMatePasswordResetCompleteView.as_view(),
        name='password_reset_complete',
    ),
]
