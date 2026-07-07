import json

from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone

from core.mixins import role_required
from nutrition.forms import MealLogForm, WaterIntakeForm
from nutrition.models import Food
from nutrition.services.summary_service import get_daily_summary, get_weekly_calories, log_water_intake
from students.models import Student


@role_required('student')
def nutrition_tracking(request):
    profile, _ = Student.objects.get_or_create(user=request.user)
    today = timezone.localdate()

    meal_form = MealLogForm()
    water_form = WaterIntakeForm()

    if request.method == 'POST':
        action = request.POST.get('action', 'log_meal')
        if action == 'log_water':
            water_form = WaterIntakeForm(request.POST)
            if water_form.is_valid():
                log_water_intake(profile, water_form.cleaned_data['amount_ml'], today)
                messages.success(request, 'Water intake logged successfully.')
                return redirect('nutrition_tracking')
            messages.error(request, 'Could not log water. Please check the amount (50–2000 ml).')
        else:
            meal_form = MealLogForm(request.POST)
            if meal_form.is_valid():
                meal_form.save(student=profile)
                get_daily_summary(profile, today)
                messages.success(request, 'Meal logged successfully.')
                return redirect('nutrition_tracking')
            messages.error(request, 'Could not log meal. Please fix the errors below.')
            for field, errs in meal_form.errors.items():
                if field != '__all__':
                    messages.error(request, f'{errs[0]}')

    daily_record, todays_meals = get_daily_summary(profile, today)
    week_labels, week_data = get_weekly_calories(profile)
    food_lookup = {
        str(f.pk): {
            'name': f.name,
            'food_group': f.food_group,
            'calories': f.calories_per_serving,
            'serving_size': f.serving_size,
        }
        for f in Food.objects.filter(is_active=True)
    }

    return render(request, 'nutrition_tracking.html', {
        'meal_form': meal_form,
        'water_form': water_form,
        'daily_record': daily_record,
        'todays_meals': todays_meals,
        'week_labels': json.dumps(week_labels),
        'week_data': json.dumps(week_data),
        'food_lookup': json.dumps(food_lookup),
    })
