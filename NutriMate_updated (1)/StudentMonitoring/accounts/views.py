import json

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.shortcuts import redirect, render
from django.utils import timezone

from django.urls import reverse, reverse_lazy

from django.views.decorators.http import require_http_methods

from accounts.forms import FaceLoginForm, LoginForm, RegistrationForm
from accounts.models import LoginHistory, User
from accounts.services.audit_service import log_audit
from accounts.services.auth_service import get_role_redirect_url, log_login_attempt
from ai_services.services.face_service import register_faces, verify_face
from core.mixins import role_required
from notifications.models import Notification
from notifications.services.notification_service import NotificationService
from students.models import GuidanceCounselor, Student
from students.services.assignment_service import assign_default_counselor
from students.services.bmi_service import update_student_metrics


class NutriMateLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse(get_role_redirect_url(self.request.user))

    def form_valid(self, form):
        remember_me = form.cleaned_data.get('remember_me')
        if remember_me:
            self.request.session.set_expiry(60 * 60 * 24 * 30)
        else:
            self.request.session.set_expiry(0)

        response = super().form_valid(form)
        log_login_attempt(
            self.request, form.cleaned_data['username'], success=True, user=self.request.user,
        )
        log_audit(self.request, 'login_success', 'User', self.request.user.pk)
        messages.success(
            self.request,
            f'Welcome back, {self.request.user.get_full_name() or self.request.user.username}!',
        )
        return response

    def form_invalid(self, form):
        log_login_attempt(self.request, form.data.get('username', ''), success=False)
        if form.errors:
            for field, errs in form.errors.items():
                if field != '__all__':
                    messages.error(self.request, f'{errs[0]}')
        messages.error(self.request, 'Sign in failed. Please check your credentials.')
        return super().form_invalid(form)


def _notify_new_student_registration(user, student):
    """Notify admins and assigned counselor about a new student account."""
    student_name = user.get_full_name() or user.username
    message = (
        f'{student_name} ({user.username}) registered as a new student. '
        f'Student ID: {student.student_id or "pending"}.'
    )
    for admin_user in User.objects.filter(role=User.ROLE_ADMIN, is_active=True):
        NotificationService.notify(
            admin_user,
            Notification.TYPE_RECOMMENDATION,
            'New student account created',
            message,
        )
    if student.assigned_counselor:
        NotificationService.notify(
            student.assigned_counselor.user,
            Notification.TYPE_RECOMMENDATION,
            NotificationService.COUNSELOR_NEW_STUDENT_TITLE,
            message,
        )


def register(request):
    if request.user.is_authenticated:
        return redirect(get_role_redirect_url(request.user))

    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.accepted_terms = True
            user.accepted_terms_at = timezone.now()
            user.save(update_fields=['accepted_terms', 'accepted_terms_at'])

            default_counselor = GuidanceCounselor.objects.first()
            student, _ = Student.objects.update_or_create(
                user=user,
                defaults={
                    'student_id': f'STU-{user.id:03d}',
                    'assigned_counselor': default_counselor,
                },
            )
            assign_default_counselor(student)
            update_student_metrics(student, record_history=False)

            log_audit(request, 'user_registered', 'User', user.pk, {'username': user.username})
            _notify_new_student_registration(user, student)
            login(request, user)
            messages.success(request, 'Account created successfully! Welcome to NutriMate.')
            return redirect(get_role_redirect_url(user))
        messages.error(request, 'Registration failed. Please correct the errors below.')
    else:
        form = RegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


class NutriMateLogoutView(LogoutView):
    next_page = reverse_lazy('landing')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            log_audit(request, 'logout', 'User', request.user.pk)
            messages.info(request, 'You have been signed out.')
        return super().dispatch(request, *args, **kwargs)


class NutriMatePasswordResetView(PasswordResetView):
    template_name = 'accounts/password_reset.html'
    email_template_name = 'accounts/password_reset_email.html'
    subject_template_name = 'accounts/password_reset_subject.txt'
    success_url = reverse_lazy('accounts:password_reset_done')


class NutriMatePasswordResetDoneView(PasswordResetDoneView):
    template_name = 'accounts/password_reset_done.html'


class NutriMatePasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'accounts/password_reset_confirm.html'
    success_url = reverse_lazy('accounts:password_reset_complete')


class NutriMatePasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'accounts/password_reset_complete.html'


def terms(request):
    return render(request, 'accounts/terms.html', {})


@require_http_methods(['GET', 'POST'])
def face_login(request):
    if request.user.is_authenticated:
        return redirect(get_role_redirect_url(request.user))

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        captures = request.POST.getlist('captures')
        try:
            user = User.objects.get(username=username, is_active=True)
        except User.DoesNotExist:
            log_login_attempt(request, username, success=False, method=LoginHistory.METHOD_FACE)
            messages.error(request, 'Face login failed.')
            return redirect('accounts:face_login')

        if not user.face_login_enabled or not captures:
            log_login_attempt(request, username, success=False, user=user, method=LoginHistory.METHOD_FACE)
            messages.error(request, 'Face login is not set up for this account.')
            return redirect('accounts:face_login')

        matched, score = verify_face(user, captures[0])
        if matched:
            login(request, user)
            log_login_attempt(request, username, success=True, user=user, method=LoginHistory.METHOD_FACE)
            log_audit(request, 'face_login_success', 'User', user.pk, {'score': score})
            messages.success(request, 'Face recognized. Signed in successfully.')
            return redirect(get_role_redirect_url(user))

        log_login_attempt(request, username, success=False, user=user, method=LoginHistory.METHOD_FACE)
        messages.error(request, 'Face not recognized. Please try again or use password login.')
        return redirect('accounts:face_login')

    return render(request, 'accounts/face_login.html', {'form': FaceLoginForm()})


@role_required('student')
def face_register(request):
    if request.method == 'POST':
        captures = request.POST.getlist('captures')
        if len(captures) < 1:
            messages.error(request, 'Capture at least one face image.')
            return redirect('accounts:face_register')

        register_faces(request.user, captures)
        log_audit(request, 'face_registered', 'User', request.user.pk, {'captures': len(captures)})
        messages.success(request, 'Face login enabled successfully.')
        return redirect('student_profile')

    return render(request, 'accounts/face_register.html')

