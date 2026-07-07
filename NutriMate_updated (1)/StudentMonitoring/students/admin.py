from django.contrib import admin

from students.models import (
    Administrator,
    BMIHistory,
    GuidanceCounselor,
    HealthRecord,
    Student,
    WeightHistory,
)


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('user', 'student_id', 'bmi', 'bmi_category', 'is_at_risk')
    list_filter = ('bmi_category', 'is_at_risk', 'activity_level')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'student_id')


admin.site.register(GuidanceCounselor)
admin.site.register(Administrator)
admin.site.register(BMIHistory)
admin.site.register(WeightHistory)
admin.site.register(HealthRecord)
