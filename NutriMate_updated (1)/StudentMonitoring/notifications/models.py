from datetime import time

from django.conf import settings
from django.db import models


class Notification(models.Model):
    TYPE_MEAL = 'meal_reminder'
    TYPE_WATER = 'water_reminder'
    TYPE_EXERCISE = 'exercise_reminder'
    TYPE_CONSULTATION = 'consultation_reminder'
    TYPE_HEALTH = 'health_alert'
    TYPE_RECOMMENDATION = 'recommendation_ready'

    TYPE_CHOICES = [
        (TYPE_MEAL, 'Meal Reminder'),
        (TYPE_WATER, 'Water Reminder'),
        (TYPE_EXERCISE, 'Exercise Reminder'),
        (TYPE_CONSULTATION, 'Consultation Reminder'),
        (TYPE_HEALTH, 'Health Alert'),
        (TYPE_RECOMMENDATION, 'Recommendation Ready'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='app_notifications',
    )
    notification_type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class ReminderPreference(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reminder_preferences',
    )
    meal_reminder_enabled = models.BooleanField(default=True)
    meal_reminder_time = models.TimeField(default=time(8, 0))
    water_reminder_enabled = models.BooleanField(default=True)
    water_reminder_time = models.TimeField(default=time(12, 0))
    exercise_reminder_enabled = models.BooleanField(default=True)
    exercise_reminder_time = models.TimeField(default=time(17, 0))
    email_notifications = models.BooleanField(default=False)

    def __str__(self):
        return f'Reminders for {self.user.username}'
