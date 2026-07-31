from django.conf import settings
from .llm import OpenAILLMProvider, GeminiLLMProvider

def get_llm_provider(user_settings=None):
    """
    Returns an instance of BaseLLMProvider based on user settings,
    falling back to environment-based configurations.
    """
    if user_settings:
        provider = user_settings.llm_provider
        model = user_settings.llm_model
        temperature = user_settings.temperature
        
        if provider == 'gemini':
            api_key = user_settings.gemini_api_key or getattr(settings, 'GEMINI_API_KEY', '')
            return GeminiLLMProvider(api_key=api_key, model=model, temperature=temperature)
        else:
            api_key = user_settings.openai_api_key or getattr(settings, 'OPENAI_API_KEY', '')
            return OpenAILLMProvider(api_key=api_key, model=model, temperature=temperature)
            
    # Default fallback to env settings
    return OpenAILLMProvider()
