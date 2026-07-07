from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from notifications.models import Notification, ReminderPreference


class NotificationService:
    COUNSELOR_RESPONSE_PREFIX = 'Student responded:'
    COUNSELOR_NEW_STUDENT_TITLE = 'New student assigned to you'

    @staticmethod
    def notify(user, notification_type, title, message, send_email=False):
        notif = Notification.objects.create(
            user=user,
            notification_type=notification_type,
            title=title,
            message=message,
        )
        prefs = ReminderPreference.objects.filter(user=user).first()
        if send_email and prefs and prefs.email_notifications and user.email:
            send_mail(
                title,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=True,
            )
        return notif

    @staticmethod
    def get_queryset_for_user(user):
        from django.db.models import Q

        qs = Notification.objects.filter(user=user)
        if user.role == 'counselor':
            return qs.filter(
                Q(title__startswith=NotificationService.COUNSELOR_RESPONSE_PREFIX)
                | Q(title=NotificationService.COUNSELOR_NEW_STUDENT_TITLE)
            )
        return qs

    @staticmethod
    def get_unread_count(user):
        if not user.is_authenticated:
            return 0
        return NotificationService.get_queryset_for_user(user).filter(is_read=False).count()

    @staticmethod
    def get_recent(user, limit=5):
        return NotificationService.get_queryset_for_user(user).order_by('-created_at')[:limit]

    @staticmethod
    def mark_read(user, notification_id=None):
        qs = NotificationService.get_queryset_for_user(user).filter(is_read=False)
        if notification_id:
            qs = qs.filter(pk=notification_id)
        return qs.update(is_read=True)

    @staticmethod
    def process_reminders(user):
        """Create time-based reminders once per day per type."""
        if user.role != 'student':
            return
        prefs, _ = ReminderPreference.objects.get_or_create(user=user)
        now = timezone.localtime()
        today = now.date()

        checks = [
            (prefs.meal_reminder_enabled, prefs.meal_reminder_time, Notification.TYPE_MEAL,
             'Meal Reminder', 'Time to log your breakfast or next meal.'),
            (prefs.water_reminder_enabled, prefs.water_reminder_time, Notification.TYPE_WATER,
             'Water Reminder', 'Stay hydrated — log your water intake.'),
            (prefs.exercise_reminder_enabled, prefs.exercise_reminder_time, Notification.TYPE_EXERCISE,
             'Exercise Reminder', 'A short walk or stretch helps maintain healthy habits.'),
        ]

        for enabled, reminder_time, ntype, title, message in checks:
            if not enabled:
                continue
            if now.time() >= reminder_time:
                already = Notification.objects.filter(
                    user=user, notification_type=ntype, created_at__date=today,
                ).exists()
                if not already:
                    NotificationService.notify(user, ntype, title, message)

    @staticmethod
    def process_schedule_reminders(user, student_profile=None):
        """Notify students about upcoming personal schedule items."""
        if user.role != 'student':
            return
        from students.models import Student, StudentScheduleItem

        profile = student_profile or Student.objects.filter(user=user).first()
        if not profile:
            return

        now = timezone.localtime()
        pending = StudentScheduleItem.objects.filter(
            student=profile, is_completed=False, reminder_sent=False, scheduled_at__gte=now,
        )

        for item in pending:
            reminder_at = timezone.localtime(item.scheduled_at) - timedelta(minutes=item.reminder_minutes_before)
            if now >= reminder_at:
                type_map = {
                    StudentScheduleItem.TYPE_MEAL: Notification.TYPE_MEAL,
                    StudentScheduleItem.TYPE_WATER: Notification.TYPE_WATER,
                    StudentScheduleItem.TYPE_WORKOUT: Notification.TYPE_EXERCISE,
                    StudentScheduleItem.TYPE_CUSTOM: Notification.TYPE_EXERCISE,
                }
                ntype = type_map.get(item.activity_type, Notification.TYPE_EXERCISE)
                NotificationService.notify(
                    user,
                    ntype,
                    f'Upcoming: {item.title}',
                    (
                        f'Reminder: {item.title} is scheduled for '
                        f'{timezone.localtime(item.scheduled_at):%b %d at %I:%M %p}.'
                        f'{" " + item.notes if item.notes else ""}'
                    ),
                )
                item.reminder_sent = True
                item.save(update_fields=['reminder_sent'])

    @staticmethod
    def notify_counselor_health_alert(student, alert_message):
        counselor = student.assigned_counselor
        if not counselor:
            return None
        user = counselor.user
        return NotificationService.notify(
            user,
            Notification.TYPE_HEALTH,
            f'Health alert: {student.user.get_full_name()}',
            alert_message,
            send_email=True,
        )
