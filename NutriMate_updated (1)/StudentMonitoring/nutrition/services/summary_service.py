from datetime import timedelta
from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from nutrition.models import MealLog, NutritionRecord


def get_daily_summary(student, date=None):
    date = date or timezone.localdate()
    meals = MealLog.objects.filter(student=student, logged_at__date=date)
    totals = meals.aggregate(
        calories=Sum('calories'),
        protein=Sum('protein_g'),
        carbs=Sum('carbs_g'),
        fat=Sum('fat_g'),
        sodium=Sum('sodium_mg'),
    )
    record, _ = NutritionRecord.objects.get_or_create(student=student, date=date)
    record.total_calories = totals['calories'] or 0
    record.protein_g = totals['protein'] or Decimal('0')
    record.carbs_g = totals['carbs'] or Decimal('0')
    record.fat_g = totals['fat'] or Decimal('0')
    record.sodium_mg = totals['sodium'] or Decimal('0')
    record.meal_count = meals.count()
    record.save()
    return record, list(meals)


def get_weekly_calories(student, end_date=None):
    end_date = end_date or timezone.localdate()
    start_date = end_date - timedelta(days=6)
    labels = []
    data = []
    current = start_date
    while current <= end_date:
        labels.append(current.strftime('%a'))
        record = NutritionRecord.objects.filter(student=student, date=current).first()
        data.append(record.total_calories if record else 0)
        current += timedelta(days=1)
    return labels, data


def log_water_intake(student, amount_ml, date=None):
    date = date or timezone.localdate()
    record, _ = NutritionRecord.objects.get_or_create(student=student, date=date)
    record.water_ml += amount_ml
    record.save()
    return record


def refresh_daily_record(student, date=None):
    get_daily_summary(student, date)
    return NutritionRecord.objects.get(student=student, date=date or timezone.localdate())
