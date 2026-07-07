from collections import Counter

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.models import AuditLog
from accounts.services.audit_service import log_audit
from admin_panel.forms import (
    AdminUserCreateForm,
    AdminUserEditForm,
    CounselorProfileForm,
    StudentProfileForm,
)
from core.mixins import role_required
from students.models import GuidanceCounselor, Student
from students.services.bmi_service import update_student_metrics

User = get_user_model()

MANAGED_ROLES = (User.ROLE_STUDENT, User.ROLE_COUNSELOR)

AUDIT_CATEGORIES = {
    'access': {
        'label': 'Account Access',
        'icon': 'box-arrow-in-right',
        'actions': {'login_success', 'logout', 'face_login_success'},
    },
    'users': {
        'label': 'User Management',
        'icon': 'people',
        'actions': {
            'user_created', 'user_updated', 'user_deleted', 'user_registered',
            'user_activated', 'user_deactivated',
        },
    },
    'security': {
        'label': 'Security',
        'icon': 'shield-lock',
        'actions': {'password_reset_by_admin', 'face_registered'},
    },
    'health': {
        'label': 'Health & Devices',
        'icon': 'heart-pulse',
        'actions': {
            'food_recognition_upload', 'food_recognition_confirmed',
            'bluetooth_device_paired',
        },
    },
}


def _audit_meta(action):
    for key, meta in AUDIT_CATEGORIES.items():
        if action in meta['actions']:
            return {
                'category': key,
                'category_label': meta['label'],
                'icon': meta['icon'],
                'label': action.replace('_', ' ').title(),
            }
    return {
        'category': 'system',
        'category_label': 'System / Data',
        'icon': 'activity',
        'label': action.replace('_', ' ').title(),
    }


def _audit_details_items(details):
    if not isinstance(details, dict):
        return []
    return [
        {'key': str(key).replace('_', ' ').title(), 'value': value}
        for key, value in details.items()
    ]


def _profile_form_class(role):
    return StudentProfileForm if role == User.ROLE_STUDENT else CounselorProfileForm


def _get_or_create_profile(user):
    if user.role == User.ROLE_STUDENT:
        profile, _ = Student.objects.get_or_create(user=user)
    else:
        profile, _ = GuidanceCounselor.objects.get_or_create(user=user)
    return profile


@role_required('admin')
def user_list(request):
    role = request.GET.get('role', 'student')
    if role not in MANAGED_ROLES:
        role = 'student'
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')  # '', 'active', 'inactive'

    users = User.objects.filter(role=role).select_related('student_profile', 'counselor_profile')
    if query:
        from django.db.models import Q
        users = users.filter(
            Q(username__icontains=query) | Q(first_name__icontains=query) |
            Q(last_name__icontains=query) | Q(email__icontains=query) |
            Q(student_profile__student_id__icontains=query) |
            Q(counselor_profile__employee_id__icontains=query),
        )
    if status == 'active':
        users = users.filter(is_active=True)
    elif status == 'inactive':
        users = users.filter(is_active=False)
    users = users.order_by('last_name', 'first_name', 'username')

    paginator = Paginator(users, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'admin_panel/user_list.html', {
        'page_obj': page_obj,
        'role': role,
        'query': query,
        'status': status,
        'student_count': User.objects.filter(role=User.ROLE_STUDENT).count(),
        'counselor_count': User.objects.filter(role=User.ROLE_COUNSELOR).count(),
        'sidebar_role': 'admin',
        'active_page': 'manage_users',
    })


@role_required('admin')
def user_create(request, role):
    if role not in MANAGED_ROLES:
        messages.error(request, 'Unknown account type.')
        return redirect('admin_panel:user_list')

    profile_form_cls = _profile_form_class(role)

    if request.method == 'POST':
        user_form = AdminUserCreateForm(request.POST)
        profile_form = profile_form_cls(request.POST)
        if user_form.is_valid() and profile_form.is_valid():
            with transaction.atomic():
                user = user_form.save(commit=False)
                user.role = role
                user.save()

                profile = profile_form.save(commit=False)
                profile.user = user
                if role == User.ROLE_STUDENT and getattr(profile_form, '_student_id_was_blank', False):
                    profile.student_id = f'STU-{user.id:03d}'
                if role == User.ROLE_COUNSELOR and getattr(profile_form, '_employee_id_was_blank', False):
                    profile.employee_id = f'GC-{user.id:03d}'
                profile.save()

                if role == User.ROLE_STUDENT:
                    update_student_metrics(profile)

            log_audit(request, 'user_created', 'User', user.pk, {
                'username': user.username, 'role': role,
            })
            messages.success(request, f'{user.get_full_name() or user.username} was created as a {role}.')
            return redirect(f"{reverse('admin_panel:user_list')}?role={role}")
    else:
        user_form = AdminUserCreateForm()
        profile_form = profile_form_cls()

    return render(request, 'admin_panel/user_form.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'role': role,
        'mode': 'create',
        'sidebar_role': 'admin',
        'active_page': 'manage_users',
    })


@role_required('admin')
def user_edit(request, pk):
    target = get_object_or_404(User, pk=pk)
    if target.role not in MANAGED_ROLES:
        messages.error(request, 'Administrator accounts can\u2019t be managed from this page.')
        return redirect('admin_panel:user_list')

    profile = _get_or_create_profile(target)
    profile_form_cls = _profile_form_class(target.role)

    if request.method == 'POST':
        user_form = AdminUserEditForm(request.POST, instance=target)
        profile_form = profile_form_cls(request.POST, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            with transaction.atomic():
                user, password_changed = user_form.save()

                saved_profile = profile_form.save(commit=False)
                saved_profile.user = user
                if target.role == User.ROLE_STUDENT and getattr(profile_form, '_student_id_was_blank', False):
                    saved_profile.student_id = f'STU-{user.id:03d}'
                if target.role == User.ROLE_COUNSELOR and getattr(profile_form, '_employee_id_was_blank', False):
                    saved_profile.employee_id = f'GC-{user.id:03d}'
                saved_profile.save()

                if target.role == User.ROLE_STUDENT:
                    update_student_metrics(saved_profile)

            log_audit(request, 'user_updated', 'User', user.pk, {'username': user.username})
            if password_changed:
                log_audit(request, 'password_reset_by_admin', 'User', user.pk, {'username': user.username})
            messages.success(request, 'Account updated.')
            return redirect(f"{reverse('admin_panel:user_list')}?role={target.role}")
    else:
        user_form = AdminUserEditForm(instance=target)
        profile_form = profile_form_cls(instance=profile)

    return render(request, 'admin_panel/user_form.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'role': target.role,
        'mode': 'edit',
        'target': target,
        'sidebar_role': 'admin',
        'active_page': 'manage_users',
    })


@role_required('admin')
@require_POST
def user_toggle_active(request, pk):
    target = get_object_or_404(User, pk=pk)
    if target.role not in MANAGED_ROLES:
        messages.error(request, 'Administrator accounts can\u2019t be managed from this page.')
        return redirect('admin_panel:user_list')
    if target.pk == request.user.pk:
        messages.error(request, "You can't deactivate your own account.")
        return redirect(f"{reverse('admin_panel:user_list')}?role={target.role}")

    target.is_active = not target.is_active
    target.save(update_fields=['is_active'])
    log_audit(
        request,
        'user_activated' if target.is_active else 'user_deactivated',
        'User', target.pk, {'username': target.username},
    )
    messages.success(
        request,
        f"{target.get_full_name() or target.username} was "
        f"{'reactivated' if target.is_active else 'deactivated'}.",
    )
    return redirect(f"{reverse('admin_panel:user_list')}?role={target.role}")


@role_required('admin')
def user_delete(request, pk):
    target = get_object_or_404(User, pk=pk)
    if target.role not in MANAGED_ROLES:
        messages.error(request, 'Administrator accounts can\u2019t be managed from this page.')
        return redirect('admin_panel:user_list')
    if target.pk == request.user.pk:
        messages.error(request, "You can't delete your own account.")
        return redirect(f"{reverse('admin_panel:user_list')}?role={target.role}")

    if request.method == 'POST':
        if request.POST.get('confirm_username', '').strip() != target.username:
            messages.error(request, 'Username confirmation did not match \u2014 nothing was deleted.')
            return redirect('admin_panel:user_delete', pk=pk)

        details = {
            'username': target.username, 'role': target.role,
            'full_name': target.get_full_name(),
        }
        role = target.role
        target.delete()
        log_audit(request, 'user_deleted', 'User', pk, details)
        messages.success(request, f"{details['full_name'] or details['username']}'s account was permanently deleted.")
        return redirect(f"{reverse('admin_panel:user_list')}?role={role}")

    return render(request, 'admin_panel/user_confirm_delete.html', {
        'target': target,
        'sidebar_role': 'admin',
        'active_page': 'manage_users',
    })


@role_required('admin')
def audit_trail(request):
    action_filter = request.GET.get('action', '').strip()
    user_filter = request.GET.get('user', '').strip()
    date_filter = request.GET.get('date', '').strip()
    category_filter = request.GET.get('category', '').strip()
    target_filter = request.GET.get('target', '').strip()

    logs = AuditLog.objects.select_related('user').all()

    if action_filter:
        logs = logs.filter(action__icontains=action_filter)
    if user_filter:
        logs = logs.filter(
            Q(user__username__icontains=user_filter) |
            Q(user__first_name__icontains=user_filter) |
            Q(user__last_name__icontains=user_filter),
        )
    if date_filter:
        logs = logs.filter(timestamp__date=date_filter)
    if target_filter:
        logs = logs.filter(
            Q(model_name__icontains=target_filter) |
            Q(object_id__icontains=target_filter),
        )

    logs = list(logs[:300])
    for log in logs:
        meta = _audit_meta(log.action)
        log.category = meta['category']
        log.category_label = meta['category_label']
        log.action_label = meta['label']
        log.action_icon = meta['icon']
        log.details_items = _audit_details_items(log.details)
        log.actor_name = log.user.get_full_name() or log.user.username if log.user else 'System'

    if category_filter:
        logs = [log for log in logs if log.category == category_filter]

    grouped = {}
    for log in logs:
        day_key = log.timestamp.strftime('%B %d, %Y')
        grouped.setdefault(day_key, []).append(log)

    category_counts = Counter(log.category for log in logs)
    summary_cards = []
    for key, meta in AUDIT_CATEGORIES.items():
        summary_cards.append({
            'key': key,
            'label': meta['label'],
            'icon': meta['icon'],
            'count': category_counts.get(key, 0),
        })
    summary_cards.append({
        'key': 'system',
        'label': 'System / Data',
        'icon': 'activity',
        'count': category_counts.get('system', 0),
    })

    action_types = (
        AuditLog.objects.order_by('action')
        .values_list('action', flat=True)
        .distinct()[:30]
    )

    return render(request, 'admin_panel/audit_trail.html', {
        'grouped_logs': grouped,
        'summary_cards': summary_cards,
        'action_types': action_types,
        'action_filter': action_filter,
        'user_filter': user_filter,
        'date_filter': date_filter,
        'category_filter': category_filter,
        'target_filter': target_filter,
        'total_shown': len(logs),
        'sidebar_role': 'admin',
        'active_page': 'audit_trail',
    })
