import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_STUDENT = 'student'

    accepted_terms = models.BooleanField(default=False)
    accepted_terms_at = models.DateTimeField(blank=True, null=True)

    ROLE_COUNSELOR = 'counselor'
    ROLE_ADMIN = 'admin'

    ROLE_CHOICES = [
        (ROLE_STUDENT, 'Student'),
        (ROLE_COUNSELOR, 'Guidance Counselor'),
        (ROLE_ADMIN, 'Administrator'),
    ]

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_STUDENT)
    phone = models.CharField(max_length=20, blank=True)
    profile_image = models.ImageField(upload_to='profiles/', blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    face_login_enabled = models.BooleanField(default=False)
    last_activity = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['username']

    def __str__(self):
        return self.get_full_name() or self.username


class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Permission(models.Model):
    codename = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['codename']

    def __str__(self):
        return self.name


class RolePermission(models.Model):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='role_permissions')
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('role', 'permission')


class LoginHistory(models.Model):
    METHOD_PASSWORD = 'password'
    METHOD_FACE = 'face'

    METHOD_CHOICES = [
        (METHOD_PASSWORD, 'Password'),
        (METHOD_FACE, 'Face Recognition'),
    ]

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='login_history', blank=True, null=True,
    )
    username_attempted = models.CharField(max_length=150, blank=True)
    login_method = models.CharField(max_length=20, choices=METHOD_CHOICES, default=METHOD_PASSWORD)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True)
    success = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name_plural = 'Login histories'


class AuditLog(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, related_name='audit_logs', blank=True, null=True,
    )
    action = models.CharField(max_length=100)
    model_name = models.CharField(max_length=100, blank=True)
    object_id = models.CharField(max_length=50, blank=True)
    details = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']


class FaceEncoding(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='face_encodings')
    encrypted_template = models.TextField()
    template_hash = models.CharField(max_length=64)
    capture_index = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    registered_at = models.DateTimeField(auto_now_add=True)
    last_used = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-registered_at']
        unique_together = ('user', 'capture_index')


class ActivityLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='activities')
    activity_type = models.CharField(max_length=50)
    description = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class Notification(models.Model):
    TYPE_MEAL = 'meal_reminder'
    TYPE_WATER = 'water_reminder'
    TYPE_EXERCISE = 'exercise_reminder'
    TYPE_RECOMMENDATION = 'recommendation_ready'
    TYPE_CONSULTATION = 'consultation_schedule'
    TYPE_HEALTH = 'health_alert'

    TYPE_CHOICES = [
        (TYPE_MEAL, 'Meal Reminder'),
        (TYPE_WATER, 'Water Reminder'),
        (TYPE_EXERCISE, 'Exercise Reminder'),
        (TYPE_RECOMMENDATION, 'Recommendation Ready'),
        (TYPE_CONSULTATION, 'Consultation Schedule'),
        (TYPE_HEALTH, 'Health Alert'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    scheduled_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
