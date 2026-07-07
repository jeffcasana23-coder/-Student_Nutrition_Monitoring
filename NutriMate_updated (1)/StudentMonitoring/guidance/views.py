import json

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.mixins import role_required
from guidance.forms import ConsultationForm, GuidanceNoteForm, counselor_can_access_student, get_accessible_students, get_counselor_profile
from guidance.models import Consultation, GuidanceNote, HealthAlert
from guidance.services.alert_service import AlertService
from nutrition.models import MealLog
from nutrition.services.summary_service import get_daily_summary
from students.models import Student


def _counselor_context(user):
    if user.role == 'admin':
        return None
    return get_counselor_profile(user)


@role_required('counselor', 'admin')
def counselor_dashboard(request):
    students = get_accessible_students(request.user)
    counselor = _counselor_context(request.user)

    if counselor:
        AlertService.sync_all_assigned(counselor)

    student_ids = students.values_list('id', flat=True)
    alert_count = HealthAlert.objects.filter(
        student_id__in=student_ids, is_resolved=False,
    ).count()
    alerts = HealthAlert.objects.filter(
        student_id__in=student_ids, is_resolved=False,
    ).select_related('student__user')[:10]

    upcoming = Consultation.objects.filter(
        student_id__in=student_ids,
        status=Consultation.STATUS_SCHEDULED,
        scheduled_at__gte=timezone.now(),
    ).select_related('student__user', 'counselor__user')[:5]

    bmi_distribution = {
        'Normal': students.filter(bmi_category='Normal').count(),
        'Underweight': students.filter(bmi_category='Underweight').count(),
        'Overweight': students.filter(bmi_category='Overweight').count(),
        'Obese': students.filter(bmi_category='Obese').count(),
    }

    return render(request, 'guidance/counselor_dashboard.html', {
        'students': students.order_by('-user__date_joined')[:8],
        'recent_students': students.order_by('-user__date_joined')[:5],
        'student_count': students.count(),
        'at_risk_count': students.filter(is_at_risk=True).count(),
        'alerts': alerts,
        'alert_count': alert_count,
        'upcoming_consultations': upcoming,
        'bmi_distribution': bmi_distribution,
        'bmi_chart_labels': json.dumps(list(bmi_distribution.keys())),
        'bmi_chart_data': json.dumps(list(bmi_distribution.values())),
        'sidebar_role': 'counselor' if request.user.role == 'counselor' else 'admin',
    })


@role_required('counselor', 'admin')
def students_list(request):
    students = get_accessible_students(request.user)
    return render(request, 'guidance/students_list.html', {
        'students': students,
        'sidebar_role': 'counselor' if request.user.role == 'counselor' else 'admin',
        'active_page': 'students',
    })


@role_required('counselor', 'admin')
def student_detail(request, pk):
    student = get_object_or_404(Student.objects.select_related('user'), pk=pk)
    if not counselor_can_access_student(request.user, student):
        messages.error(request, 'You do not have access to this student.')
        return redirect('guidance:students')

    bmi_history = student.bmi_history.all()[:8]
    chart_labels = [e.recorded_at.strftime('%b %d') for e in reversed(bmi_history)]
    chart_data = [float(e.bmi) for e in reversed(bmi_history)]
    if not chart_data:
        chart_labels = ['Current']
        chart_data = [float(student.bmi or 0)]

    daily_record, _ = get_daily_summary(student, timezone.localdate())
    recent_meals = MealLog.objects.filter(student=student).order_by('-logged_at')[:10]
    notes = GuidanceNote.objects.filter(student=student).select_related('counselor__user')[:5]
    alerts = HealthAlert.objects.filter(student=student, is_resolved=False)
    health_records = student.health_records.all()[:10]

    return render(request, 'guidance/student_detail.html', {
        'student': student,
        'daily_record': daily_record,
        'recent_meals': recent_meals,
        'notes': notes,
        'alerts': alerts,
        'health_records': health_records,
        'chart_labels': json.dumps(chart_labels),
        'chart_data': json.dumps(chart_data),
        'sidebar_role': 'counselor' if request.user.role == 'counselor' else 'admin',
        'active_page': 'students',
    })


@role_required('counselor', 'admin')
def write_note(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if not counselor_can_access_student(request.user, student):
        messages.error(request, 'You do not have access to this student.')
        return redirect('guidance:students')

    counselor = _counselor_context(request.user)
    if request.user.role == 'admin' and not counselor:
        counselor = student.assigned_counselor
        if not counselor:
            messages.error(request, 'Student has no assigned counselor.')
            return redirect('guidance:student_detail', pk=pk)

    if request.method == 'POST':
        form = GuidanceNoteForm(request.POST)
        if form.is_valid():
            note = form.save(commit=False)
            note.student = student
            note.counselor = counselor
            note.save()
            if not note.is_private:
                from notifications.models import Notification
                from notifications.services.notification_service import NotificationService
                NotificationService.notify(
                    student.user,
                    Notification.TYPE_RECOMMENDATION,
                    'New recommendation from your guidance counselor',
                    f'{note.title}: {note.content[:180]}',
                )
                messages.success(request, 'Guidance note saved and shared with the student.')
            else:
                messages.success(request, 'Guidance note saved (private, counselor-only).')
            return redirect('guidance:student_detail', pk=pk)
    else:
        form = GuidanceNoteForm()

    return render(request, 'guidance/write_note.html', {
        'form': form,
        'student': student,
        'sidebar_role': 'counselor' if request.user.role == 'counselor' else 'admin',
        'active_page': 'students',
    })


@role_required('counselor', 'admin')
def consultations_view(request):
    students = get_accessible_students(request.user)
    student_ids = students.values_list('id', flat=True)
    counselor = _counselor_context(request.user)

    if request.method == 'POST':
        form = ConsultationForm(request.POST, user=request.user)
        if form.is_valid():
            consultation = form.save(commit=False)
            if counselor:
                consultation.counselor = counselor
            elif consultation.student.assigned_counselor:
                consultation.counselor = consultation.student.assigned_counselor
            else:
                messages.error(request, 'Student has no assigned counselor.')
                return redirect('guidance:consultations')
            consultation.save()
            from notifications.models import Notification
            from notifications.services.notification_service import NotificationService
            NotificationService.notify(
                consultation.student.user,
                Notification.TYPE_CONSULTATION,
                'New consultation scheduled',
                f"Your guidance counselor scheduled a consultation on "
                f"{consultation.scheduled_at.strftime('%b %d, %Y at %I:%M %p')}"
                f"{' — ' + consultation.topic if consultation.topic else ''}. "
                f"View it under My Schedule.",
                send_email=True,
            )
            messages.success(request, 'Consultation scheduled and student notified.')
            return redirect('guidance:consultations')
    else:
        form = ConsultationForm(user=request.user)

    consultations = Consultation.objects.filter(
        student_id__in=student_ids,
    ).select_related('student__user', 'counselor__user').order_by('-scheduled_at')

    return render(request, 'guidance/consultations.html', {
        'form': form,
        'consultations': consultations,
        'sidebar_role': 'counselor' if request.user.role == 'counselor' else 'admin',
        'active_page': 'consultations',
    })


@role_required('counselor', 'admin')
def consultations_manage_view(request):
    students = get_accessible_students(request.user)
    student_ids = students.values_list('id', flat=True)
    counselor = _counselor_context(request.user)
    consultation_queryset = Consultation.objects.filter(student_id__in=student_ids)
    editing_consultation = None

    if request.method == 'POST':
        action = request.POST.get('action', 'save_consultation')

        if action == 'cancel_consultation':
            consultation = get_object_or_404(
                consultation_queryset.select_related('student__user'),
                pk=request.POST.get('consultation_id'),
            )
            consultation.status = Consultation.STATUS_CANCELLED
            consultation.save(update_fields=['status', 'updated_at'])
            from notifications.models import Notification
            from notifications.services.notification_service import NotificationService
            NotificationService.notify(
                consultation.student.user,
                Notification.TYPE_CONSULTATION,
                'Consultation cancelled',
                f"Your consultation on {consultation.scheduled_at.strftime('%b %d, %Y at %I:%M %p')} was cancelled.",
                send_email=True,
            )
            messages.success(request, 'Consultation cancelled and student notified.')
            return redirect('guidance:consultations')

        consultation_id = request.POST.get('consultation_id')
        if consultation_id:
            editing_consultation = get_object_or_404(
                consultation_queryset.select_related('student__user'),
                pk=consultation_id,
            )

        form = ConsultationForm(request.POST, user=request.user, instance=editing_consultation)
        if form.is_valid():
            previous_scheduled_at = editing_consultation.scheduled_at if editing_consultation else None
            previous_status = editing_consultation.status if editing_consultation else None
            consultation = form.save(commit=False)
            if counselor:
                consultation.counselor = counselor
            elif consultation.student.assigned_counselor:
                consultation.counselor = consultation.student.assigned_counselor
            else:
                messages.error(request, 'Student has no assigned counselor.')
                return redirect('guidance:consultations')

            from notifications.models import Notification
            from notifications.services.notification_service import NotificationService
            consultation.save()

            is_update = bool(consultation_id)
            was_rescheduled = is_update and previous_scheduled_at != consultation.scheduled_at
            status_changed = is_update and previous_status != consultation.status
            if consultation.status == Consultation.STATUS_CANCELLED:
                title = 'Consultation cancelled'
                body = f"Your consultation on {consultation.scheduled_at.strftime('%b %d, %Y at %I:%M %p')} was cancelled."
            elif was_rescheduled:
                title = 'Consultation rescheduled'
                body = (
                    f"Your guidance counselor rescheduled your consultation to "
                    f"{consultation.scheduled_at.strftime('%b %d, %Y at %I:%M %p')}"
                    f"{' - ' + consultation.topic if consultation.topic else ''}. "
                    f"View it under My Schedule."
                )
            elif is_update or status_changed:
                title = 'Consultation updated'
                body = (
                    f"Your consultation on {consultation.scheduled_at.strftime('%b %d, %Y at %I:%M %p')} "
                    f"was updated. View it under My Schedule."
                )
            else:
                title = 'New consultation scheduled'
                body = (
                    f"Your guidance counselor scheduled a consultation on "
                    f"{consultation.scheduled_at.strftime('%b %d, %Y at %I:%M %p')}"
                    f"{' - ' + consultation.topic if consultation.topic else ''}. "
                    f"View it under My Schedule."
                )
            NotificationService.notify(
                consultation.student.user,
                Notification.TYPE_CONSULTATION,
                title,
                body,
                send_email=True,
            )
            messages.success(
                request,
                'Consultation updated and student notified.' if is_update else 'Consultation scheduled and student notified.',
            )
            return redirect('guidance:consultations')
    else:
        edit_id = request.GET.get('edit')
        if edit_id:
            editing_consultation = get_object_or_404(consultation_queryset, pk=edit_id)
            form = ConsultationForm(user=request.user, instance=editing_consultation)
        else:
            form = ConsultationForm(user=request.user)

    consultations = consultation_queryset.select_related(
        'student__user', 'counselor__user',
    ).order_by('-scheduled_at')

    return render(request, 'guidance/consultations.html', {
        'form': form,
        'consultations': consultations,
        'editing_consultation': editing_consultation,
        'sidebar_role': 'counselor' if request.user.role == 'counselor' else 'admin',
        'active_page': 'consultations',
    })


@role_required('counselor', 'admin')
def health_alerts_view(request):
    students = get_accessible_students(request.user)
    student_ids = students.values_list('id', flat=True)

    if request.method == 'POST' and request.POST.get('alert_id'):
        alert = get_object_or_404(HealthAlert, pk=request.POST['alert_id'], student_id__in=student_ids)
        alert.is_resolved = True
        alert.resolved_at = timezone.now()
        alert.resolved_by = request.user
        alert.save()
        messages.success(request, 'Alert marked as resolved.')
        return redirect('guidance:health_alerts')

    alerts = HealthAlert.objects.filter(
        student_id__in=student_ids, is_resolved=False,
    ).select_related('student__user')

    return render(request, 'guidance/health_alerts.html', {
        'alerts': alerts,
        'sidebar_role': 'counselor' if request.user.role == 'counselor' else 'admin',
        'active_page': 'alerts',
    })
