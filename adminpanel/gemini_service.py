"""Google Gemini chat integration for HydroSmart assistant."""

from django.conf import settings

GEMINI_MODEL_LABELS = {
    'gemini-2.5-flash': 'Gemini 2.5 Flash',
    'gemini-2.5-pro': 'Gemini 2.5 Pro',
    'gemini-2.5-flash-lite': 'Gemini 2.5 Flash Lite',
}

SYSTEM_INSTRUCTION = """You are HydroSmart Assistant — a friendly, expert helper for the HydroSmart water delivery platform.

Help users with:
- Ordering water bottles and choosing plans
- Registration, login, and customer dashboard
- Delivery tracking and agency information
- Pricing, deposits, and payments
- General questions about clean water delivery

Be concise, warm, and professional. Use short paragraphs or bullet points when helpful.
If you don't know something specific about their account, suggest they log in or contact support at support@hydrosmart.com."""


def get_available_models():
    return [
        {'id': mid, 'label': GEMINI_MODEL_LABELS.get(mid, mid)}
        for mid in settings.GEMINI_MODEL_IDS
    ]


def _normalize_history(history):
    """Convert frontend history to Gemini format."""
    normalized = []
    for item in history or []:
        role = item.get('role', '')
        content = (item.get('content') or '').strip()
        if not content:
            continue
        if role == 'assistant':
            role = 'model'
        if role not in ('user', 'model'):
            continue
        normalized.append({'role': role, 'parts': [content]})
    return normalized[-20:]


def chat_with_gemini(message, model_id=None, history=None):
    """
    Send a message to Gemini and return the assistant reply.
    Raises ValueError for config/validation errors.
    """
    if not settings.GEMINI_API_KEY:
        raise ValueError('Chat assistant is not configured. Please set GEMINI_API_KEY.')

    message = (message or '').strip()
    if not message:
        raise ValueError('Message cannot be empty.')
    if len(message) > 4000:
        raise ValueError('Message is too long (max 4000 characters).')

    model_id = model_id or settings.GEMINI_DEFAULT_MODEL
    if model_id not in settings.GEMINI_MODEL_IDS:
        raise ValueError('Invalid model selected.')

    try:
        import google.generativeai as genai
    except ImportError as exc:
        raise ValueError('Gemini library is not installed.') from exc

    genai.configure(api_key=settings.GEMINI_API_KEY)

    model = genai.GenerativeModel(
        model_name=model_id,
        system_instruction=SYSTEM_INSTRUCTION,
    )

    gemini_history = _normalize_history(history)
    chat = model.start_chat(history=gemini_history)
    response = chat.send_message(message)

    reply = (response.text or '').strip()
    if not reply:
        raise ValueError('Empty response from AI. Please try again.')

    return {
        'reply': reply,
        'model': model_id,
    }
