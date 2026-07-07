from datetime import timedelta

from django.core.exceptions import PermissionDenied
from django.utils import timezone

from accounts.models import AuditLog, LoginHistory, User
from guidance.forms import get_accessible_students
from guidance.models import Consultation, HealthAlert
from nutrition.models import MealLog, NutritionRecord
from recommendations.models import Recommendation
from students.models import GuidanceCounselor, Student


def get_student_report_data(student):
    today = timezone.localdate()
    week_start = today - timedelta(days=6)

    bmi_history = list(student.bmi_history.all()[:15])
    weight_history = list(student.weight_history.all()[:15])
    meals = list(MealLog.objects.filter(student=student).order_by('-logged_at')[:30])
    weekly_records = list(
        NutritionRecord.objects.filter(
            student=student, date__gte=week_start,
        ).order_by('date'),
    )
    recommendations = list(
        Recommendation.objects.filter(student=student, is_active=True).exclude(category='general')[:10],
    )

    macro_totals = {'protein': 0, 'carbs': 0, 'fat': 0}
    for record in weekly_records:
        macro_totals['protein'] += float(record.protein_g)
        macro_totals['carbs'] += float(record.carbs_g)
        macro_totals['fat'] += float(record.fat_g)

    insights = []
    if student.bmi_category == 'Normal':
        insights.append(('success', 'BMI within healthy range'))
    else:
        insights.append(('warning', f'BMI category: {student.bmi_category}'))

    if weekly_records:
        avg_cal = sum(r.total_calories for r in weekly_records) / len(weekly_records)
        if avg_cal < student.daily_calorie_goal * 0.8:
            insights.append(('warning', 'Average calorie intake below daily goal'))
        else:
            insights.append(('info', 'Calorie intake is on track this week'))

    if macro_totals['protein'] < len(weekly_records) * 50:
        insights.append(('warning', 'Protein intake could be higher'))

    return {
        'report_role': 'student',
        'profile': student,
        'bmi_history': bmi_history,
        'weight_history': weight_history,
        'meals': meals,
        'weekly_records': weekly_records,
        'recommendations': recommendations,
        'macro_chart_labels': ['Protein', 'Carbs', 'Fat'],
        'macro_chart_data': [
            round(macro_totals['protein'], 1),
            round(macro_totals['carbs'], 1),
            round(macro_totals['fat'], 1),
        ],
        'insights': insights,
    }


def get_counselor_report_data(user):
    students = get_accessible_students(user)
    student_ids = students.values_list('id', flat=True)

    bmi_breakdown = {
        'Normal': students.filter(bmi_category='Normal').count(),
        'Underweight': students.filter(bmi_category='Underweight').count(),
        'Overweight': students.filter(bmi_category='Overweight').count(),
        'Obese': students.filter(bmi_category='Obese').count(),
    }
    at_risk = students.filter(is_at_risk=True)
    consultations = Consultation.objects.filter(student_id__in=student_ids).select_related(
        'student__user',
    ).order_by('-scheduled_at')[:20]
    alerts = list(HealthAlert.objects.filter(
        student_id__in=student_ids, is_resolved=False,
    ).select_related('student__user')[:10])
    alert_count = HealthAlert.objects.filter(student_id__in=student_ids, is_resolved=False).count()

    return {
        'report_role': 'counselor',
        'students': students,
        'at_risk_students': at_risk,
        'bmi_breakdown': bmi_breakdown,
        'consultations': consultations,
        'alerts': alerts,
        'alert_count': alert_count,
        'macro_chart_labels': list(bmi_breakdown.keys()),
        'macro_chart_data': list(bmi_breakdown.values()),
    }


def get_admin_report_data():
    students = Student.objects.select_related('user').all()
    user_counts = {
        'students': User.objects.filter(role=User.ROLE_STUDENT).count(),
        'counselors': User.objects.filter(role=User.ROLE_COUNSELOR).count(),
        'admins': User.objects.filter(role=User.ROLE_ADMIN).count(),
    }
    recent_accounts = list(
        User.objects.filter(role=User.ROLE_STUDENT).select_related('student_profile').order_by('-date_joined')[:15],
    )
    recent_meals = list(
        MealLog.objects.select_related('student__user').order_by('-logged_at')[:40],
    )

    return {
        'report_role': 'admin',
        'students': students,
        'recent_accounts': recent_accounts,
        'recent_meals': recent_meals,
        'at_risk_count': students.filter(is_at_risk=True).count(),
        'user_counts': user_counts,
        'total_users': User.objects.count(),
        'total_meals': MealLog.objects.count(),
        'total_consultations': Consultation.objects.count(),
        'open_alerts': HealthAlert.objects.filter(is_resolved=False).count(),
        'login_attempts': LoginHistory.objects.count(),
        'successful_logins': LoginHistory.objects.filter(success=True).count(),
        'audit_logs': AuditLog.objects.count(),
        'counselors': GuidanceCounselor.objects.select_related('user').count(),
        'macro_chart_labels': ['Students', 'Counselors', 'Admins'],
        'macro_chart_data': [
            user_counts['students'],
            user_counts['counselors'],
            user_counts['admins'],
        ],
    }


def resolve_student_for_export(user, student_id=None):
    if user.role == User.ROLE_STUDENT:
        return Student.objects.get(user=user)
    if student_id:
        student = Student.objects.get(pk=student_id)
        if user.role == User.ROLE_ADMIN:
            return student
        from guidance.forms import counselor_can_access_student
        if counselor_can_access_student(user, student):
            return student
        raise PermissionDenied('Access denied')
    if user.role == User.ROLE_STUDENT:
        return Student.objects.get(user=user)
    students = get_accessible_students(user)
    return students.first()
