from django.conf import settings

from .gemini_service import get_available_models


def chatbot_context(request):
    return {
        'chatbot_enabled': bool(getattr(settings, 'GEMINI_API_KEY', '')),
        'chatbot_models': get_available_models(),
        'chatbot_default_model': getattr(settings, 'GEMINI_DEFAULT_MODEL', 'gemini-2.5-flash'),
    }
