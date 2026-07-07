from django.db import models


class ChatLog(models.Model):
    """Anonymized record of a question asked to the landing-page assistant.

    Intentionally carries no user/session/IP reference — the assistant is
    open to anonymous visitors, and this log exists purely so the school
    can see what people actually ask and grow the FAQ knowledge base over
    time, not to track any individual visitor.
    """

    question = models.CharField(
        max_length=300,
        help_text='Visitor question, truncated to the same 300-char limit enforced at the API level.',
    )
    matched_question = models.CharField(
        max_length=200, blank=True,
        help_text='FAQ entry that answered this question, if any.',
    )
    was_answered = models.BooleanField(
        default=False,
        help_text='False means the fallback answer was returned — a candidate for a new FAQ entry.',
    )
    asked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-asked_at']

    def __str__(self):
        return self.question[:60]
