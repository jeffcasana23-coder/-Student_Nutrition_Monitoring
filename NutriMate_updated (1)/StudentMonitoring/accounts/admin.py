from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from accounts.models import (
    ActivityLog,
    AuditLog,
    FaceEncoding,
    LoginHistory,
    Notification,
    User,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'is_staff', 'is_active')
    list_filter = ('role', 'is_staff', 'is_active')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('NutriMate', {'fields': ('role', 'phone', 'profile_image', 'is_verified', 'face_login_enabled')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('NutriMate', {'fields': ('role',)}),
    )


@admin.register(LoginHistory)
class LoginHistoryAdmin(admin.ModelAdmin):
    list_display = ('username_attempted', 'user', 'success', 'login_method', 'timestamp')
    list_filter = ('success', 'login_method')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'user', 'model_name', 'timestamp', 'ip_address')
    list_filter = ('action', 'model_name')
    search_fields = ('action', 'user__username', 'object_id')


admin.site.register(FaceEncoding)
admin.site.register(ActivityLog)
admin.site.register(Notification)
