import json

from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie

from accounts.models import AuditLog, LoginHistory, User
from core.mixins import role_required
from guidance.models import Consultation, HealthAlert
from notifications.services.notification_service import NotificationService
from nutrition.models import MealLog
from nutrition.services.summary_service import get_daily_summary
from recommendations.models import Recommendation
from students.models import GuidanceCounselor, Student


@ensure_csrf_cookie
def landing(request):
    return render(request, 'landing.html')


@role_required('student')
def student_dashboard(request):
    profile, _ = Student.objects.get_or_create(user=request.user)
    bmi_history = profile.bmi_history.all()[:4]
    chart_labels = [entry.recorded_at.strftime('%b %d') for entry in reversed(bmi_history)]
    chart_data = [float(entry.bmi) for entry in reversed(bmi_history)]

    if not chart_data:
        chart_labels = ['Current']
        chart_data = [float(profile.bmi or 0)]

    daily_record, _ = get_daily_summary(profile, timezone.localdate())
    rec_count = Recommendation.objects.filter(student=profile, is_active=True).count()
    latest_health = profile.health_records.first()
    NotificationService.process_reminders(request.user)

    return render(request, 'student_dashboard.html', {
        'profile': profile,
        'daily_record': daily_record,
        'rec_count': rec_count,
        'latest_health': latest_health,
        'unread_notifications': NotificationService.get_unread_count(request.user),
        'chart_labels': json.dumps(chart_labels),
        'chart_data': json.dumps(chart_data),
    })


@role_required('admin')
def admin_dashboard(request):
    students = Student.objects.select_related('user').all()
    at_risk_count = students.filter(is_at_risk=True).count()
    return render(request, 'admin_dashboard.html', {
        'students': students,
        'at_risk_count': at_risk_count,
        'total_users': User.objects.count(),
        'student_users': User.objects.filter(role=User.ROLE_STUDENT).count(),
        'counselor_users': User.objects.filter(role=User.ROLE_COUNSELOR).count(),
        'admin_users': User.objects.filter(role=User.ROLE_ADMIN).count(),
        'total_meals': MealLog.objects.count(),
        'total_consultations': Consultation.objects.count(),
        'open_alerts': HealthAlert.objects.filter(is_resolved=False).count(),
        'login_attempts': LoginHistory.objects.count(),
        'audit_log_count': AuditLog.objects.count(),
        'counselor_profiles': GuidanceCounselor.objects.count(),
    })


