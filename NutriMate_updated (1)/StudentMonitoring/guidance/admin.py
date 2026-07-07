from django.contrib import admin

from guidance.models import Consultation, GuidanceNote, HealthAlert


@admin.register(Consultation)
class ConsultationAdmin(admin.ModelAdmin):
    list_display = ('student', 'counselor', 'scheduled_at', 'status')
    list_filter = ('status',)


@admin.register(GuidanceNote)
class GuidanceNoteAdmin(admin.ModelAdmin):
    list_display = ('title', 'student', 'counselor', 'created_at')
    search_fields = ('title', 'content')


@admin.register(HealthAlert)
class HealthAlertAdmin(admin.ModelAdmin):
    list_display = ('student', 'alert_type', 'severity', 'is_resolved', 'created_at')
    list_filter = ('severity', 'is_resolved', 'alert_type')
