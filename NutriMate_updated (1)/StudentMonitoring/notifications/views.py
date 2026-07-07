from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import models
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.mixins import role_required
from guidance.models import Consultation
from notifications.forms import ReminderPreferenceForm
from notifications.models import Notification, ReminderPreference
from notifications.services.notification_service import NotificationService
from students.forms import ConsultationResponseForm
from students.models import Student


@login_required
def notification_center(request):
    profile = None
    pending_consultations = []
    response_form = ConsultationResponseForm()

    NotificationService.process_reminders(request.user)
    if request.user.role == 'student':
        profile = Student.objects.filter(user=request.user).first()
        if profile:
            NotificationService.process_schedule_reminders(request.user, profile)
            pending_consultations = Consultation.objects.filter(
                models.Q(scheduled_at__gte=timezone.now()) | models.Q(student_response=''),
                student=profile,
                status=Consultation.STATUS_SCHEDULED,
            ).filter(
                student_response='',
            ).select_related('counselor__user').order_by('scheduled_at')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'mark_all_read':
            NotificationService.mark_read(request.user)
            messages.success(request, 'All notifications marked as read.')
            return redirect('notifications:center')
        if action == 'mark_read':
            NotificationService.mark_read(request.user, request.POST.get('notification_id'))
            return redirect('notifications:center')
        if action == 'respond_consultation' and request.user.role == 'student':
            profile = Student.objects.filter(user=request.user).first()
            consultation = get_object_or_404(
                Consultation,
                pk=request.POST.get('consultation_id'),
                student=profile,
            )
            response_form = ConsultationResponseForm(request.POST)
            if response_form.is_valid():
                consultation.student_response = response_form.cleaned_data['response']
                consultation.student_responded_at = timezone.now()
                consultation.save(update_fields=['student_response', 'student_responded_at'])
                NotificationService.notify(
                    consultation.counselor.user,
                    Notification.TYPE_CONSULTATION,
                    f'Student responded: {profile.user.get_full_name()}',
                    (
                        f'{profile.user.get_full_name()} replied to the consultation on '
                        f'{consultation.scheduled_at:%b %d, %Y at %I:%M %p}: '
                        f'{consultation.student_response}'
                    ),
                )
                messages.success(request, 'Your response was sent to your guidance counselor.')
                return redirect('notifications:center')
            messages.error(request, 'Please enter a response before submitting.')

    notifications = NotificationService.get_queryset_for_user(request.user).order_by('-created_at')[:50]

    prefs = ReminderPreference.objects.filter(user=request.user).first()
    sidebar_role = request.user.role if request.user.role in ('student', 'counselor', 'admin') else 'student'
    if request.user.role == 'admin':
        sidebar_role = 'admin'
    elif request.user.role == 'counselor':
        sidebar_role = 'counselor'

    return render(request, 'notifications/center.html', {
        'notifications': notifications,
        'unread_count': NotificationService.get_unread_count(request.user),
        'pending_consultations': pending_consultations,
        'response_form': response_form,
        'prefs': prefs,
        'sidebar_role': sidebar_role,
        'active_page': 'notifications',
    })


@role_required('student', 'counselor', 'admin')
def reminder_settings(request):
    prefs, _ = ReminderPreference.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = ReminderPreferenceForm(request.POST, instance=prefs)
        if form.is_valid():
            form.save()
            messages.success(request, 'Reminder preferences saved.')
            return redirect('notifications:settings')
    else:
        form = ReminderPreferenceForm(instance=prefs)

    sidebar_role = 'student'
    if request.user.role == 'counselor':
        sidebar_role = 'counselor'
    elif request.user.role == 'admin':
        sidebar_role = 'admin'

    return render(request, 'notifications/settings.html', {
        'form': form,
        'sidebar_role': sidebar_role,
        'active_page': 'notifications',
    })
