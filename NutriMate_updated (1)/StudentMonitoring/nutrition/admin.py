from django.contrib import admin

from nutrition.models import Food, MealLog, NutritionRecord


@admin.register(Food)
class FoodAdmin(admin.ModelAdmin):
    list_display = ('name', 'food_group', 'calories_per_serving', 'is_active')
    list_filter = ('food_group', 'is_active')
    search_fields = ('name',)


@admin.register(MealLog)
class MealLogAdmin(admin.ModelAdmin):
    list_display = ('food_name', 'student', 'meal_type', 'calories', 'logged_at')
    list_filter = ('meal_type', 'source')
    search_fields = ('food_name', 'student__user__username')


@admin.register(NutritionRecord)
class NutritionRecordAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'total_calories', 'water_ml', 'meal_count')
    list_filter = ('date',)
