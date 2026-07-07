from django.contrib import admin

from recommendations.models import Recommendation


@admin.register(Recommendation)
class RecommendationAdmin(admin.ModelAdmin):
    list_display = ('title', 'student', 'category', 'priority', 'is_active', 'generated_at')
    list_filter = ('category', 'priority', 'is_active', 'source')
    search_fields = ('title', 'student__user__username')
