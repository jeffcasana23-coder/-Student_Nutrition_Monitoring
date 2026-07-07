from django.conf import settings
from django.db import models


class Food(models.Model):
    GROUP_FRUITS = 'fruits'
    GROUP_VEGETABLES = 'vegetables'
    GROUP_GRAINS = 'grains'
    GROUP_PROTEIN = 'protein'
    GROUP_DAIRY = 'dairy'
    GROUP_FATS = 'fats'

    GROUP_CHOICES = [
        (GROUP_FRUITS, 'Fruits'),
        (GROUP_VEGETABLES, 'Vegetables'),
        (GROUP_GRAINS, 'Grains'),
        (GROUP_PROTEIN, 'Protein'),
        (GROUP_DAIRY, 'Dairy'),
        (GROUP_FATS, 'Fats'),
    ]

    name = models.CharField(max_length=100, unique=True)
    food_group = models.CharField(max_length=20, choices=GROUP_CHOICES)
    calories_per_serving = models.IntegerField(default=100)
    protein_g = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    carbs_g = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    fat_g = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    sugar_g = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    fiber_g = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    sodium_mg = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    serving_size = models.CharField(max_length=50, default='100g')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class MealLog(models.Model):
    MEAL_BREAKFAST = 'breakfast'
    MEAL_LUNCH = 'lunch'
    MEAL_DINNER = 'dinner'
    MEAL_SNACK = 'snack'

    MEAL_CHOICES = [
        (MEAL_BREAKFAST, 'Breakfast'),
        (MEAL_LUNCH, 'Lunch'),
        (MEAL_DINNER, 'Dinner'),
        (MEAL_SNACK, 'Snack'),
    ]

    SOURCE_MANUAL = 'manual'
    SOURCE_AI = 'ai'

    SOURCE_CHOICES = [
        (SOURCE_MANUAL, 'Manual'),
        (SOURCE_AI, 'AI Recognition'),
    ]

    student = models.ForeignKey(
        'students.Student', on_delete=models.CASCADE, related_name='meal_logs',
    )
    food = models.ForeignKey(Food, on_delete=models.SET_NULL, blank=True, null=True)
    meal_type = models.CharField(max_length=20, choices=MEAL_CHOICES)
    food_name = models.CharField(max_length=200)
    food_group = models.CharField(max_length=20, blank=True)
    serving_size = models.CharField(max_length=50, default='1 serving')
    calories = models.IntegerField(default=0)
    protein_g = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    carbs_g = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    fat_g = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    sugar_g = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    fiber_g = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    sodium_mg = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    quantity = models.DecimalField(max_digits=5, decimal_places=2, default=1)
    notes = models.TextField(blank=True)
    image = models.ImageField(upload_to='meals/', blank=True, null=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default=SOURCE_MANUAL)
    logged_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-logged_at']

    @property
    def date(self):
        return self.logged_at.date()


class NutritionRecord(models.Model):
    """Daily aggregated nutrition summary per student."""

    student = models.ForeignKey(
        'students.Student', on_delete=models.CASCADE, related_name='nutrition_records',
    )
    date = models.DateField()
    total_calories = models.IntegerField(default=0)
    protein_g = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    carbs_g = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    fat_g = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    sugar_g = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    fiber_g = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    sodium_mg = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    water_ml = models.IntegerField(default=0)
    meal_count = models.IntegerField(default=0)
    nutrition_score = models.IntegerField(default=0)

    class Meta:
        ordering = ['-date']
        unique_together = ('student', 'date')
