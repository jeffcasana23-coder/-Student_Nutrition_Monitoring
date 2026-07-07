from django.conf import settings
from django.db import models


class Consultation(models.Model):
    STATUS_SCHEDULED = 'scheduled'
    STATUS_COMPLETED = 'completed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_NO_SHOW = 'no_show'

    STATUS_CHOICES = [
        (STATUS_SCHEDULED, 'Scheduled'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_CANCELLED, 'Cancelled'),
        (STATUS_NO_SHOW, 'No Show'),
    ]

    counselor = models.ForeignKey(
        'students.GuidanceCounselor', on_delete=models.CASCADE, related_name='consultations',
    )
    student = models.ForeignKey(
        'students.Student', on_delete=models.CASCADE, related_name='consultations',
    )
    scheduled_at = models.DateTimeField()
    duration_minutes = models.IntegerField(default=30)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_SCHEDULED)
    topic = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    guidance_text = models.TextField(blank=True)
    student_response = models.TextField(blank=True)
    student_responded_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-scheduled_at']

    def __str__(self):
        return f'{self.student} — {self.scheduled_at:%Y-%m-%d %H:%M}'


class GuidanceNote(models.Model):
    counselor = models.ForeignKey(
        'students.GuidanceCounselor', on_delete=models.CASCADE, related_name='notes_written',
    )
    student = models.ForeignKey(
        'students.Student', on_delete=models.CASCADE, related_name='guidance_notes',
    )
    title = models.CharField(max_length=200)
    content = models.TextField()
    is_private = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class HealthAlert(models.Model):
    SEVERITY_LOW = 'low'
    SEVERITY_MEDIUM = 'medium'
    SEVERITY_HIGH = 'high'
    SEVERITY_CRITICAL = 'critical'

    SEVERITY_CHOICES = [
        (SEVERITY_LOW, 'Low'),
        (SEVERITY_MEDIUM, 'Medium'),
        (SEVERITY_HIGH, 'High'),
        (SEVERITY_CRITICAL, 'Critical'),
    ]

    student = models.ForeignKey(
        'students.Student', on_delete=models.CASCADE, related_name='health_alerts',
    )
    alert_type = models.CharField(max_length=50)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default=SEVERITY_MEDIUM)
    message = models.TextField()
    is_resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(blank=True, null=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        blank=True, null=True, related_name='resolved_alerts',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.alert_type} — {self.student}'
