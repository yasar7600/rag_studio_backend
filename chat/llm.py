from abc import ABC, abstractmethod
import openai
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

class BaseLLMProvider(ABC):
    @abstractmethod
    def generate_response(self, prompt: str, system_prompt: str = None, history: list[dict] = None) -> str:
        """Sends chat request to LLM and returns text response."""
        pass

class OpenAILLMProvider(BaseLLMProvider):
    def __init__(self, api_key: str = None, model: str = 'gpt-4o-mini', temperature: float = 0.7):
        self.api_key = api_key or getattr(settings, 'OPENAI_API_KEY', '')
        self.model = model
        self.temperature = temperature
        
        if self.api_key:
            self.client = openai.OpenAI(api_key=self.api_key)
        else:
            self.client = None
            logger.warning("OpenAI API Key not set. OpenAILLMProvider will return mock responses.")

    def generate_response(self, prompt: str, system_prompt: str = None, history: list[dict] = None) -> str:
        if not self.client:
            return (
                "Hello! This is a mock AI response from RAG Studio. "
                "To get real answers based on your documents, please go to the Settings "
                "page and save a valid OpenAI API Key."
            )

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
            
        if history:
            for msg in history:
                messages.append({
                    "role": msg['role'], 
                    "content": msg['content']
                })
                
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error calling OpenAI Chat API: {e}", exc_info=True)
            return f"Error generating LLM response: {str(e)}"

import requests

class GeminiLLMProvider(BaseLLMProvider):
    def __init__(self, api_key: str = None, model: str = 'gemini-1.5-flash', temperature: float = 0.7):
        self.api_key = api_key or getattr(settings, 'GEMINI_API_KEY', '')
        
        clean_model = model.replace('models/', '')
        if clean_model == 'gemini-1.5-flash':
            clean_model = 'gemini-2.5-flash'
        elif clean_model == 'gemini-1.5-pro':
            clean_model = 'gemini-2.5-pro'
            
        self.model = clean_model
        self.temperature = temperature

    def generate_response(self, prompt: str, system_prompt: str = None, history: list[dict] = None) -> str:
        if not self.api_key:
            return (
                "Hello! This is a mock AI response from RAG Studio. "
                "To get real answers based on your documents, please go to the Settings "
                "page and save a valid Gemini API Key."
            )

        # Map chat role terms to Gemini REST API format
        contents = []
        if history:
            for msg in history:
                role = "model" if msg['role'] == "assistant" else "user"
                contents.append({
                    "role": role,
                    "parts": [{"text": msg['content']}]
                })
                
        contents.append({
            "role": "user",
            "parts": [{"text": prompt}]
        })
        
        # Build API url
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        headers = {
            "Content-Type": "application/json"
        }
        
        # Build payload
        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": self.temperature
            }
        }
        
        # Add system instruction if present
        if system_prompt:
            payload["systemInstruction"] = {
                "parts": [{"text": system_prompt}]
            }
            
        try:
            res = requests.post(url, json=payload, headers=headers, timeout=30)
            res.raise_for_status()
            res_data = res.json()
            return res_data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            logger.error(f"Error calling Gemini REST API: {e}", exc_info=True)
            return f"Error generating Gemini LLM response: {str(e)}"
