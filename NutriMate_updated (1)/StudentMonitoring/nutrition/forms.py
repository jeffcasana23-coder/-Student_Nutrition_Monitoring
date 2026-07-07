from decimal import Decimal

from django import forms

from nutrition.models import Food, MealLog


class MealLogForm(forms.ModelForm):
    """Simplified meal log — macros auto-filled from food DB or default to 0."""

    class Meta:
        model = MealLog
        fields = ['meal_type', 'food', 'food_name', 'food_group', 'serving_size', 'calories']
        widgets = {
            'meal_type': forms.Select(attrs={'class': 'form-select'}),
            'food': forms.Select(attrs={'class': 'form-select'}),
            'food_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Grilled chicken'}),
            'food_group': forms.Select(attrs={'class': 'form-select'}, choices=[
                ('', 'Select group'),
                ('fruits', 'Fruits'),
                ('vegetables', 'Vegetables'),
                ('grains', 'Grains'),
                ('protein', 'Protein'),
                ('dairy', 'Dairy'),
                ('fats', 'Fats'),
            ]),
            'serving_size': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 1 cup'}),
            'calories': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'placeholder': 'kcal'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['food'].queryset = Food.objects.filter(is_active=True)
        self.fields['food'].required = False
        self.fields['food'].empty_label = '— Custom food —'
        self.fields['food_name'].required = False
        self.fields['calories'].required = False
        self.fields['food_group'].required = False
        self.fields['serving_size'].required = False

    def clean(self):
        cleaned = super().clean()
        food = cleaned.get('food')
        if food:
            cleaned['food_name'] = cleaned.get('food_name') or food.name
            cleaned['food_group'] = cleaned.get('food_group') or food.food_group
            if cleaned.get('calories') in (None, ''):
                cleaned['calories'] = food.calories_per_serving
            if not cleaned.get('serving_size'):
                cleaned['serving_size'] = food.serving_size
        elif not cleaned.get('food_name'):
            raise forms.ValidationError('Enter a food name or select one from the database.')
        else:
            if cleaned.get('calories') in (None, ''):
                raise forms.ValidationError('Calories are required when logging a custom food.')
            if not cleaned.get('serving_size'):
                cleaned['serving_size'] = '1 serving'
            if not cleaned.get('food_group'):
                cleaned['food_group'] = ''
        return cleaned

    def _apply_food_macros(self, meal, food):
        meal.protein_g = food.protein_g or Decimal('0')
        meal.carbs_g = food.carbs_g or Decimal('0')
        meal.fat_g = food.fat_g or Decimal('0')
        meal.sugar_g = food.sugar_g or Decimal('0')
        meal.fiber_g = food.fiber_g or Decimal('0')
        meal.sodium_mg = food.sodium_mg or Decimal('0')

    def save(self, commit=True, student=None):
        meal = super().save(commit=False)
        if student:
            meal.student = student
        food = self.cleaned_data.get('food')
        if food:
            meal.food = food
            if not meal.food_name:
                meal.food_name = food.name
            if not meal.food_group:
                meal.food_group = food.food_group
            if not meal.calories:
                meal.calories = food.calories_per_serving
            if not meal.serving_size:
                meal.serving_size = food.serving_size
            self._apply_food_macros(meal, food)
        else:
            meal.protein_g = Decimal('0')
            meal.carbs_g = Decimal('0')
            meal.fat_g = Decimal('0')
            meal.sugar_g = Decimal('0')
            meal.fiber_g = Decimal('0')
            meal.sodium_mg = Decimal('0')
        if commit:
            meal.save()
        return meal


class WaterIntakeForm(forms.Form):
    amount_ml = forms.IntegerField(min_value=50, max_value=2000, initial=250, widget=forms.NumberInput(attrs={
        'class': 'form-control',
        'placeholder': 'Amount in ml',
    }))
