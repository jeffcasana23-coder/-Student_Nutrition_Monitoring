from decimal import Decimal

from django.conf import settings
from django.db import models


class GuidanceCounselor(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='counselor_profile',
    )
    employee_id = models.CharField(max_length=20, unique=True, blank=True)
    department = models.CharField(max_length=100, default='Guidance Office')
    specialization = models.CharField(max_length=200, blank=True)
    office_location = models.CharField(max_length=200, blank=True)
    bio = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['user__last_name']

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Administrator(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='admin_profile',
    )
    employee_id = models.CharField(max_length=20, unique=True, blank=True)
    department = models.CharField(max_length=100, default='IT / Administration')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Student(models.Model):
    GENDER_MALE = 'M'
    GENDER_FEMALE = 'F'
    GENDER_OTHER = 'O'

    GENDER_CHOICES = [
        (GENDER_MALE, 'Male'),
        (GENDER_FEMALE, 'Female'),
        (GENDER_OTHER, 'Other'),
    ]

    ACTIVITY_SEDENTARY = 'sedentary'
    ACTIVITY_LIGHT = 'light'
    ACTIVITY_MODERATE = 'moderate'
    ACTIVITY_ACTIVE = 'active'
    ACTIVITY_EXTRA = 'extra'

    ACTIVITY_CHOICES = [
        (ACTIVITY_SEDENTARY, 'Sedentary'),
        (ACTIVITY_LIGHT, 'Lightly Active'),
        (ACTIVITY_MODERATE, 'Moderately Active'),
        (ACTIVITY_ACTIVE, 'Very Active'),
        (ACTIVITY_EXTRA, 'Extra Active'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='student_profile',
    )
    student_id = models.CharField(max_length=20, unique=True, blank=True)
    date_of_birth = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, default=GENDER_MALE)
    grade = models.CharField(max_length=20, blank=True)
    section = models.CharField(max_length=20, blank=True)
    height_cm = models.DecimalField(max_digits=5, decimal_places=2, default=170)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2, default=70)
    blood_type = models.CharField(max_length=5, blank=True)
    bmi = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    bmi_category = models.CharField(max_length=20, blank=True)
    ideal_weight_kg = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    ideal_calories = models.IntegerField(default=2000)
    health_conditions = models.TextField(blank=True)
    allergies = models.TextField(blank=True)
    dietary_preferences = models.TextField(blank=True, help_text='Vegetarian, halal, etc.')
    activity_level = models.CharField(max_length=20, choices=ACTIVITY_CHOICES, default=ACTIVITY_MODERATE)
    guardian_name = models.CharField(max_length=150, blank=True)
    guardian_phone = models.CharField(max_length=20, blank=True)
    emergency_contact = models.CharField(max_length=150, blank=True)
    emergency_phone = models.CharField(max_length=20, blank=True)
    daily_water_goal_ml = models.IntegerField(default=2000)
    daily_calorie_goal = models.IntegerField(default=2000)
    is_at_risk = models.BooleanField(default=False)
    assigned_counselor = models.ForeignKey(
        GuidanceCounselor, on_delete=models.SET_NULL, blank=True, null=True,
        related_name='assigned_students',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['user__last_name', 'user__first_name']

    def __str__(self):
        return self.user.get_full_name() or self.user.username

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        from datetime import date
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )


class BMIHistory(models.Model):
    SOURCE_MANUAL = 'manual'
    SOURCE_BLUETOOTH = 'bluetooth'
    SOURCE_PROFILE = 'profile'

    SOURCE_CHOICES = [
        (SOURCE_MANUAL, 'Manual Entry'),
        (SOURCE_BLUETOOTH, 'Bluetooth Scale'),
        (SOURCE_PROFILE, 'Profile Update'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='bmi_history')
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2)
    height_cm = models.DecimalField(max_digits=5, decimal_places=2)
    bmi = models.DecimalField(max_digits=5, decimal_places=2)
    bmi_category = models.CharField(max_length=20)
    recorded_at = models.DateTimeField(auto_now_add=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default=SOURCE_MANUAL)

    class Meta:
        ordering = ['-recorded_at']
        verbose_name_plural = 'BMI histories'


class WeightHistory(models.Model):
    SOURCE_MANUAL = 'manual'
    SOURCE_BLUETOOTH = 'bluetooth'
    SOURCE_PROFILE = 'profile'

    SOURCE_CHOICES = [
        (SOURCE_MANUAL, 'Manual Entry'),
        (SOURCE_BLUETOOTH, 'Bluetooth Scale'),
        (SOURCE_PROFILE, 'Profile Update'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='weight_history')
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2)
    recorded_at = models.DateTimeField(auto_now_add=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default=SOURCE_MANUAL)

    class Meta:
        ordering = ['-recorded_at']
        verbose_name_plural = 'Weight histories'


class StudentScheduleItem(models.Model):
    TYPE_MEAL = 'meal'
    TYPE_WORKOUT = 'workout'
    TYPE_WATER = 'water'
    TYPE_CUSTOM = 'custom'

    TYPE_CHOICES = [
        (TYPE_MEAL, 'Meal'),
        (TYPE_WORKOUT, 'Workout'),
        (TYPE_WATER, 'Water'),
        (TYPE_CUSTOM, 'Custom'),
    ]

    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name='schedule_items',
    )
    title = models.CharField(max_length=200)
    activity_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TYPE_CUSTOM)
    scheduled_at = models.DateTimeField()
    reminder_minutes_before = models.PositiveIntegerField(default=15)
    notes = models.TextField(blank=True)
    is_completed = models.BooleanField(default=False)
    reminder_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['scheduled_at']

    def __str__(self):
        return f'{self.title} — {self.scheduled_at:%Y-%m-%d %H:%M}'


class HealthRecord(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='health_records')
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    heart_rate = models.IntegerField(blank=True, null=True)
    steps = models.IntegerField(blank=True, null=True)
    sleep_hours = models.DecimalField(max_digits=4, decimal_places=1, blank=True, null=True)
    calories_burned = models.IntegerField(blank=True, null=True)
    notes = models.TextField(blank=True)
    source = models.CharField(max_length=20, default='manual')
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-recorded_at']
