from django.contrib import admin

from ai_services.models import FoodRecognition, MLModel


@admin.register(MLModel)
class MLModelAdmin(admin.ModelAdmin):
    list_display = ('name', 'model_type', 'version', 'is_active', 'accuracy')
    list_filter = ('model_type', 'is_active')


@admin.register(FoodRecognition)
class FoodRecognitionAdmin(admin.ModelAdmin):
    list_display = ('student', 'confidence', 'status', 'model_used', 'created_at')
    list_filter = ('status', 'model_used')
