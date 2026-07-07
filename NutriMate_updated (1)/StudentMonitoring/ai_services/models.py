from django.db import models


class MLModel(models.Model):
    TYPE_RECOMMENDATION = 'recommendation'
    TYPE_FOOD = 'food_recognition'
    TYPE_FACE = 'face_recognition'

    TYPE_CHOICES = [
        (TYPE_RECOMMENDATION, 'Recommendation Engine'),
        (TYPE_FOOD, 'Food Recognition'),
        (TYPE_FACE, 'Face Recognition'),
    ]

    name = models.CharField(max_length=100)
    model_type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    version = models.CharField(max_length=20, default='1.0')
    model_path = models.CharField(max_length=500, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=False)
    accuracy = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.name} v{self.version}'


class FoodRecognition(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_REJECTED = 'rejected'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_CONFIRMED, 'Confirmed'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    student = models.ForeignKey(
        'students.Student', on_delete=models.CASCADE, related_name='food_recognitions',
    )
    image = models.ImageField(upload_to='food_recognition/')
    detected_items = models.JSONField(default=list)
    confidence = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    model_used = models.CharField(max_length=50, default='simulation')
    meal_log = models.ForeignKey(
        'nutrition.MealLog', on_delete=models.SET_NULL, blank=True, null=True, related_name='recognitions',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'FoodRecognition #{self.pk} — {self.student}'
