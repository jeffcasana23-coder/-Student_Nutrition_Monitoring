from django.contrib import messages
from django.db import models
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.mixins import role_required
from guidance.models import Consultation
from notifications.models import Notification
from notifications.services.notification_service import NotificationService
from students.forms import ConsultationResponseForm, StudentProfileForm, StudentScheduleForm
from students.models import Student, StudentScheduleItem
from students.services.bmi_service import update_student_metrics


@role_required('student')
def student_profile(request):
    profile, _ = Student.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = StudentProfileForm(request.POST, instance=profile)
        if form.is_valid():
            old_weight = profile.weight_kg
            old_height = profile.height_cm
            form.save()
            if profile.weight_kg != old_weight or profile.height_cm != old_height:
                update_student_metrics(profile)
            else:
                update_student_metrics(profile, record_history=False)
            messages.success(request, 'Profile updated successfully.')
            return redirect('student_profile')
        messages.error(request, 'Could not update profile. Please fix the errors below.')
    else:
        form = StudentProfileForm(instance=profile)

    return render(request, 'student_profile.html', {
        'form': form,
        'profile': profile,
    })


@role_required('student')
def student_schedule(request):
    profile, _ = Student.objects.get_or_create(user=request.user)
    now = timezone.now()

    schedule_form = StudentScheduleForm()
    response_form = ConsultationResponseForm()

    if request.method == 'POST':
        action = request.POST.get('action', 'create_schedule')

        if action == 'create_schedule':
            schedule_form = StudentScheduleForm(request.POST)
            if schedule_form.is_valid():
                item = schedule_form.save(commit=False)
                item.student = profile
                item.save()
                messages.success(request, 'Personal schedule created. You will be reminded before it starts.')
                return redirect('student_schedule')
            messages.error(request, 'Could not create schedule. Please check the form.')

        elif action == 'delete_schedule':
            item = get_object_or_404(StudentScheduleItem, pk=request.POST.get('schedule_id'), student=profile)
            item.delete()
            messages.success(request, 'Schedule item removed.')
            return redirect('student_schedule')

        elif action == 'complete_schedule':
            item = get_object_or_404(StudentScheduleItem, pk=request.POST.get('schedule_id'), student=profile)
            item.is_completed = True
            item.save(update_fields=['is_completed'])
            messages.success(request, 'Marked as completed.')
            return redirect('student_schedule')

        elif action == 'respond_consultation':
            consultation = get_object_or_404(
                Consultation, pk=request.POST.get('consultation_id'), student=profile,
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
                return redirect('student_schedule')
            messages.error(request, 'Please enter a response before submitting.')

    NotificationService.process_schedule_reminders(request.user, profile)

    upcoming_consultations = Consultation.objects.filter(
        models.Q(scheduled_at__gte=now) | models.Q(student_response=''),
        student=profile,
        status=Consultation.STATUS_SCHEDULED,
    ).select_related('counselor__user').order_by('scheduled_at')

    past_consultations = Consultation.objects.filter(
        student=profile, scheduled_at__lt=now,
    ).exclude(
        pk__in=upcoming_consultations.values('pk'),
    ).select_related('counselor__user').order_by('-scheduled_at')[:10]

    personal_schedule = StudentScheduleItem.objects.filter(
        student=profile, is_completed=False, scheduled_at__gte=now,
    ).order_by('scheduled_at')

    past_schedule = StudentScheduleItem.objects.filter(
        student=profile,
    ).filter(
        models.Q(is_completed=True) | models.Q(scheduled_at__lt=now),
    ).order_by('-scheduled_at')[:10]

    return render(request, 'student_schedule.html', {
        'upcoming_consultations': upcoming_consultations,
        'past_consultations': past_consultations,
        'personal_schedule': personal_schedule,
        'past_schedule': past_schedule,
        'schedule_form': schedule_form,
        'response_form': response_form,
        'profile': profile,
    })
