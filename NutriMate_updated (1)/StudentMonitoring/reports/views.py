import json

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render

from accounts.models import User
from core.mixins import role_required
from reports.services.export_service import bmi_pdf_response, food_log_excel_response
from reports.services.report_data import (
    get_admin_report_data,
    get_counselor_report_data,
    get_student_report_data,
    resolve_student_for_export,
)
from students.models import Student


@role_required('student', 'admin', 'counselor')
def reports(request):
    user = request.user

    if user.role == User.ROLE_STUDENT:
        profile, _ = Student.objects.get_or_create(user=user)
        context = get_student_report_data(profile)
        context['sidebar_role'] = 'student'
    elif user.role == User.ROLE_COUNSELOR:
        context = get_counselor_report_data(user)
        context['sidebar_role'] = 'counselor'
    else:
        context = get_admin_report_data()
        context['sidebar_role'] = 'admin'

    context['macro_chart_labels'] = json.dumps(context.get('macro_chart_labels', []))
    context['macro_chart_data'] = json.dumps(context.get('macro_chart_data', []))
    context['export_students'] = _export_student_options(user)

    return render(request, 'reports.html', context)


def _export_student_options(user):
    if user.role == User.ROLE_STUDENT:
        return Student.objects.filter(user=user)
    if user.role == User.ROLE_ADMIN:
        return Student.objects.select_related('user').all()
    from guidance.forms import get_accessible_students
    return get_accessible_students(user)


@role_required('student', 'admin', 'counselor')
def export_bmi_pdf(request):
    student_id = request.GET.get('student_id')
    try:
        student = resolve_student_for_export(request.user, student_id)
    except (Student.DoesNotExist, PermissionDenied):
        messages.error(request, 'Unable to export report for that student.')
        return redirect('reports')
    if not student:
        messages.error(request, 'No student data available for export.')
        return redirect('reports')
    return bmi_pdf_response(student)


@role_required('student', 'admin', 'counselor')
def export_food_log_excel(request):
    student_id = request.GET.get('student_id')
    try:
        student = resolve_student_for_export(request.user, student_id)
    except (Student.DoesNotExist, PermissionDenied):
        messages.error(request, 'Unable to export food log for that student.')
        return redirect('reports')
    if not student:
        messages.error(request, 'No student data available for export.')
        return redirect('reports')
    return food_log_excel_response(student)
