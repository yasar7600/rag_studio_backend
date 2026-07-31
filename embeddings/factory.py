from django.conf import settings
from .providers import OpenAIEmbeddingProvider, GeminiEmbeddingProvider

def get_embedding_provider(user_settings=None):
    """
    Returns an instance of EmbeddingProvider based on the user's settings.
    Falls back to system-wide configurations or default OpenAI provider.
    """
    if user_settings:
        provider = user_settings.embedding_provider
        
        if provider == 'gemini':
            api_key = user_settings.gemini_api_key or getattr(settings, 'GEMINI_API_KEY', '')
            return GeminiEmbeddingProvider(api_key=api_key)
        else:
            api_key = user_settings.openai_api_key or getattr(settings, 'OPENAI_API_KEY', '')
            return OpenAIEmbeddingProvider(api_key=api_key)
            
    # Default to system-wide OpenAI embedding
    return OpenAIEmbeddingProvider()
