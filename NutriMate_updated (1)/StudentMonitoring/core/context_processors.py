from notifications.services.notification_service import NotificationService


def notifications_context(request):
    if request.user.is_authenticated:
        NotificationService.process_reminders(request.user)
        if request.user.role == 'student':
            from students.models import Student
            profile = Student.objects.filter(user=request.user).first()
            if profile:
                NotificationService.process_schedule_reminders(request.user, profile)
        return {
            'unread_notification_count': NotificationService.get_unread_count(request.user),
            'recent_notifications': NotificationService.get_recent(request.user, 5),
        }
    return {
        'unread_notification_count': 0,
        'recent_notifications': [],
    }
