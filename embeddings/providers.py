from abc import ABC, abstractmethod
import openai
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

class EmbeddingProvider(ABC):
    @abstractmethod
    def embed_query(self, text: str) -> list[float]:
        """Generate embedding vector for a single query string."""
        pass

    @abstractmethod
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embedding vectors for a list of document chunk strings."""
        pass

class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self, api_key: str = None, model: str = 'text-embedding-3-small'):
        self.api_key = api_key or getattr(settings, 'OPENAI_API_KEY', '')
        self.model = model
        
        if self.api_key:
            self.client = openai.OpenAI(api_key=self.api_key)
        else:
            self.client = None
            logger.warning("OpenAI API Key not set. Embedding provider will return empty/mock vectors.")

    def embed_query(self, text: str) -> list[float]:
        if not self.client:
            # Return dummy 1536 dimension vector for local testing
            return [0.0] * 1536
        try:
            response = self.client.embeddings.create(
                input=[text],
                model=self.model
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Error calling OpenAI Embeddings: {e}")
            return [0.0] * 1536

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if not self.client:
            # Return dummy 1536 dimension vectors for local testing
            return [[0.0] * 1536 for _ in texts]
        
        try:
            # OpenAI supports batching inputs
            response = self.client.embeddings.create(
                input=texts,
                model=self.model
            )
            return [item.embedding for item in response.data]
        except Exception as e:
            logger.error(f"Error calling OpenAI Batch Embeddings: {e}")
            return [[0.0] * 1536 for _ in texts]

import requests

class GeminiEmbeddingProvider(EmbeddingProvider):
    def __init__(self, api_key: str = None, model: str = 'gemini-embedding-2'):
        self.api_key = api_key or getattr(settings, 'GEMINI_API_KEY', '')
        self.model = model if model.startswith('models/') else f"models/{model}"
        
        if not self.api_key:
            logger.warning("Gemini API Key not set. GeminiEmbeddingProvider will return empty/mock vectors.")

    def embed_query(self, text: str) -> list[float]:
        if not self.api_key:
            return [0.0] * 1536
            
        url = f"https://generativelanguage.googleapis.com/v1beta/{self.model}:embedContent?key={self.api_key}"
        payload = {
            "content": {
                "parts": [{"text": text}]
            },
            "outputDimensionality": 1536
        }
        
        try:
            res = requests.post(url, json=payload, headers={"Content-Type": "application/json"})
            res.raise_for_status()
            data = res.json()
            return data["embedding"]["values"]
        except Exception as e:
            logger.error(f"Error calling Gemini Embedding: {e}", exc_info=True)
            return [0.0] * 1536

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if not self.api_key:
            return [[0.0] * 1536 for _ in texts]
            
        url = f"https://generativelanguage.googleapis.com/v1beta/{self.model}:batchEmbedContents?key={self.api_key}"
        requests_list = []
        for text in texts:
            requests_list.append({
                "model": self.model,
                "content": {
                    "parts": [{"text": text}]
                },
                "outputDimensionality": 1536
            })
            
        payload = {
            "requests": requests_list
        }
        
        try:
            res = requests.post(url, json=payload, headers={"Content-Type": "application/json"})
            res.raise_for_status()
            data = res.json()
            embeddings = [item["values"] for item in data["embeddings"]]
            return embeddings
        except Exception as e:
            logger.error(f"Error calling Gemini Batch Embeddings: {e}", exc_info=True)
            return [[0.0] * 1536 for _ in texts]
