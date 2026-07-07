import json

from django.http import JsonResponse
from django.views.decorators.http import require_POST

from assistant.knowledge_base import QUICK_SUGGESTIONS, get_best_match
from assistant.models import ChatLog


@require_POST
def ask(request):
    """Answer a visitor's question on the public landing page.

    Intentionally open to anonymous users (no login_required / role_required)
    since this is meant for prospective/inquiring students who haven't
    registered yet.
    """
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        payload = {}

    message = str(payload.get('message') or '').strip()
    if not message:
        return JsonResponse({'ok': False, 'error': 'Please type a question first.'}, status=400)
    if len(message) > 300:
        message = message[:300]

    reply, matched_question = get_best_match(message)

    # Anonymized logging only: no user, session, or IP is stored. This lets
    # the school see what visitors actually ask (and which questions the FAQ
    # can't answer yet) without tracking who asked it.
    try:
        ChatLog.objects.create(
            question=message,
            matched_question=matched_question or '',
            was_answered=bool(matched_question),
        )
    except Exception:
        pass  # logging is best-effort and must never break the chat reply

    return JsonResponse({'ok': True, 'reply': reply, 'suggestions': QUICK_SUGGESTIONS})
