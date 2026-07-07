from django.db import models


class Recommendation(models.Model):
    CATEGORY_BREAKFAST = 'breakfast'
    CATEGORY_LUNCH = 'lunch'
    CATEGORY_DINNER = 'dinner'
    CATEGORY_SNACK = 'snack'
    CATEGORY_WATER = 'water'
    CATEGORY_CALORIES = 'calories'
    CATEGORY_EXERCISE = 'exercise'
    CATEGORY_HABIT = 'habit'
    CATEGORY_GENERAL = 'general'

    CATEGORY_CHOICES = [
        (CATEGORY_BREAKFAST, 'Breakfast'),
        (CATEGORY_LUNCH, 'Lunch'),
        (CATEGORY_DINNER, 'Dinner'),
        (CATEGORY_SNACK, 'Snacks'),
        (CATEGORY_WATER, 'Water'),
        (CATEGORY_CALORIES, 'Calories'),
        (CATEGORY_EXERCISE, 'Exercise'),
        (CATEGORY_HABIT, 'Healthy Habits'),
        (CATEGORY_GENERAL, 'General'),
    ]

    PRIORITY_HIGH = 'high'
    PRIORITY_MEDIUM = 'medium'
    PRIORITY_LOW = 'low'
    PRIORITY_ONGOING = 'ongoing'

    PRIORITY_CHOICES = [
        (PRIORITY_HIGH, 'High Priority'),
        (PRIORITY_MEDIUM, 'Medium Priority'),
        (PRIORITY_LOW, 'Low Priority'),
        (PRIORITY_ONGOING, 'Ongoing'),
    ]

    SOURCE_RULE = 'rule_based'
    SOURCE_ML = 'ml_model'

    SOURCE_CHOICES = [
        (SOURCE_RULE, 'Rule Based'),
        (SOURCE_ML, 'ML Model'),
    ]

    student = models.ForeignKey(
        'students.Student', on_delete=models.CASCADE, related_name='recommendations',
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default=CATEGORY_GENERAL)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default=PRIORITY_MEDIUM)
    meal_plan = models.JSONField(default=dict, blank=True)
    calorie_target = models.IntegerField(blank=True, null=True)
    protein_target_g = models.DecimalField(max_digits=6, decimal_places=1, blank=True, null=True)
    water_target_ml = models.IntegerField(blank=True, null=True)
    exercise_minutes = models.IntegerField(blank=True, null=True)
    input_features = models.JSONField(default=dict, blank=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default=SOURCE_RULE)
    is_active = models.BooleanField(default=True)
    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-generated_at']

    def __str__(self):
        return f'{self.title} ({self.student})'
