from django.test import TestCase
from django.contrib.auth import get_user_model
from chat.models import Chat, Message
from chat.llm_factory import get_llm_provider
from chat.llm import OpenAILLMProvider

User = get_user_model()

class ChatAndLLMTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='chatuser@example.com', password='password123')

    def test_chat_session_creation(self):
        chat = Chat.objects.create(user=self.user, title='RAG Discussion')
        self.assertEqual(chat.title, 'RAG Discussion')
        self.assertEqual(chat.messages.count(), 0)

    def test_message_creation(self):
        chat = Chat.objects.create(user=self.user, title='RAG Discussion')
        msg = Message.objects.create(
            chat=chat,
            role='user',
            content='What is pgvector?'
        )
        self.assertEqual(msg.chat.id, chat.id)
        self.assertEqual(msg.role, 'user')
        self.assertEqual(msg.content, 'What is pgvector?')

    def test_llm_factory_and_mock_provider(self):
        user_settings = self.user.settings
        # Get provider
        provider = get_llm_provider(user_settings)
        self.assertIsInstance(provider, OpenAILLMProvider)
        
        # Test mock response when API key is not supplied
        response = provider.generate_response(
            prompt="Hello RAG",
            system_prompt="You are a helpful assistant"
        )
        self.assertIn("mock AI response", response)
        self.assertIn("Settings", response)
