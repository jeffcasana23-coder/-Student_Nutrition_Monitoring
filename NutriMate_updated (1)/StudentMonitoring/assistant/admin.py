from django.contrib import admin

from assistant.models import ChatLog


@admin.register(ChatLog)
class ChatLogAdmin(admin.ModelAdmin):
    list_display = ('question', 'matched_question', 'was_answered', 'asked_at')
    list_filter = ('was_answered',)
    search_fields = ('question', 'matched_question')
    readonly_fields = ('question', 'matched_question', 'was_answered', 'asked_at')
    ordering = ('-asked_at',)

    def has_add_permission(self, request):
        return False
