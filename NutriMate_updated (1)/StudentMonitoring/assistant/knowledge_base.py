"""Simple keyword-matched FAQ knowledge base for the landing page chatbot.

This is intentionally lightweight (no external ML dependency) so it works on
any host without extra setup. Each entry lists a few keywords/phrases; the
entry whose keywords best match the visitor's message wins. If nothing
matches well enough, a helpful fallback answer is returned instead of a
generic "I don't understand" response.
"""

FAQ_ENTRIES = [
    {
        'keywords': ['register', 'sign up', 'signup', 'create account', 'new account', 'join'],
        'question': 'How do I create an account?',
        'answer': (
            "Tap \u201cGet Started\u201d on the homepage, fill in your name, LRN, and school email, "
            "then set a password. You'll be signed in as a student right away."
        ),
    },
    {
        'keywords': ['login', 'log in', 'sign in', 'password', 'forgot password', 'reset'],
        'question': 'How do I log in or reset my password?',
        'answer': (
            'Use the Login button at the top of the page. If you forgot your password, use the '
            '"Forgot password" link on the login screen to reset it by email.'
        ),
    },
    {
        'keywords': ['face', 'face login', 'face id', 'camera login', 'facial'],
        'question': 'How does face login work?',
        'answer': (
            'Face login lets you sign in using your camera instead of typing a password. You set it '
            'up once from your profile; it needs a secure (HTTPS) connection and camera permission to work.'
        ),
    },
    {
        'keywords': ['bmi', 'growth', 'weight', 'height', 'underweight', 'obese'],
        'question': 'How does BMI tracking work?',
        'answer': (
            'Enter your height and weight in your profile and NutriMate calculates your BMI automatically, '
            'showing where you fall on the underweight-to-obese gauge and how it changes over time.'
        ),
    },
    {
        'keywords': ['meal', 'food', 'log meal', 'snap', 'photo', 'picture of food', 'calories', 'diet log'],
        'question': 'How do I log a meal?',
        'answer': (
            'Go to Nutrition Tracking and either add a meal manually or use "Snap & Log" to photograph your '
            'food \u2014 NutriMate estimates the calories and nutrients for you to confirm.'
        ),
    },
    {
        'keywords': ['recommend', 'recommendation', 'diet plan', 'target', 'goal', 'hydration', 'protein'],
        'question': 'What are smart recommendations?',
        'answer': (
            'Based on your BMI, age, and activity, NutriMate suggests daily calorie, protein, and hydration '
            'targets, plus tips tailored to your profile.'
        ),
    },
    {
        'keywords': ['device', 'bluetooth', 'watch', 'band', 'wearable', 'scale', 'sync', 'fitness tracker'],
        'question': 'How do I connect a fitness device?',
        'answer': (
            'Open Health Devices from your dashboard. You can pair a real Bluetooth LE device, such as a '
            'heart-rate strap or compatible fitness band, directly from a supported browser.'
        ),
    },
    {
        'keywords': ['counselor', 'guidance', 'consultation', 'at risk', 'appointment', 'talk to someone'],
        'question': 'How do I reach my guidance counselor?',
        'answer': (
            'Your assigned guidance counselor can see your BMI trends and health alerts, schedule consultations '
            'with you, and leave notes. You\u2019ll get a notification whenever they share something with you.'
        ),
    },
    {
        'keywords': ['notification', 'alert', 'reminder'],
        'question': 'What do notifications tell me?',
        'answer': (
            'You\u2019ll be notified about counselor messages, health alerts, and reminders to log meals or sync '
            'your device, so you never miss an update.'
        ),
    },
    {
        'keywords': ['report', 'export', 'pdf', 'download report'],
        'question': 'Can I export my health reports?',
        'answer': (
            'Yes \u2014 the Reports section lets students, counselors, and admins export BMI and nutrition '
            'history as a downloadable report.'
        ),
    },
    {
        'keywords': ['privacy', 'data', 'safe', 'secure', 'confidential'],
        'question': 'Is my health data private?',
        'answer': (
            'Your health data is only visible to you and your assigned guidance counselor. Counselor notes are '
            'private by default unless a counselor chooses to share one with you directly.'
        ),
    },
    {
        'keywords': ['hello', 'hi', 'hey', 'good morning', 'good afternoon'],
        'question': None,  # greeting entry, hidden from the suggestion chips
        'answer': (
            "Hi! I'm the NutriMate assistant. Ask me about registering, BMI tracking, logging meals, "
            "connecting a device, or reaching your guidance counselor."
        ),
    },
    {
        'keywords': ['thank', 'thanks', 'thank you'],
        'question': None,
        'answer': "You're welcome! Let me know if there's anything else you'd like to know about NutriMate.",
    },
]

FALLBACK_ANSWER = (
    "I don't have a ready answer for that yet. Try asking about registering, BMI tracking, logging meals, "
    "connecting a Bluetooth device, or your guidance counselor \u2014 or reach out to your school's guidance "
    "office directly for anything else."
)

QUICK_SUGGESTIONS = [
    'How do I create an account?',
    'How does BMI tracking work?',
    'How do I log a meal?',
    'How do I connect a fitness device?',
    'How do I reach my guidance counselor?',
]


def get_best_answer(message):
    """Return the best-matching FAQ answer for a free-text visitor message."""
    answer, _matched_question = get_best_match(message)
    return answer


def get_best_match(message):
    """Return (answer, matched_question) for a free-text visitor message.

    `matched_question` is None when nothing scored above zero (i.e. the
    fallback answer was used) — callers use this to flag unmatched
    questions for FAQ-gap analysis without storing the visitor's identity.
    """
    text = (message or '').strip().lower()
    if not text:
        return FALLBACK_ANSWER, None

    best_entry = None
    best_score = 0
    for entry in FAQ_ENTRIES:
        score = sum(1 for kw in entry['keywords'] if kw in text)
        if score > best_score:
            best_score, best_entry = score, entry

    if best_entry and best_score > 0:
        return best_entry['answer'], best_entry.get('question')
    return FALLBACK_ANSWER, None
