from django.test import TestCase
from django.contrib.auth import get_user_model
from documents.models import Document
from documents.chunker import split_text_into_chunks

User = get_user_model()

class DocumentAndChunkerTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='testuser@example.com', password='password123')

    def test_document_model_creation(self):
        doc = Document.objects.create(
            user=self.user,
            name='test_file.pdf',
            file_type='pdf',
            file_size=1024,
            status='PENDING'
        )
        self.assertEqual(doc.name, 'test_file.pdf')
        self.assertEqual(doc.status, 'PENDING')
        self.assertEqual(doc.user.email, 'testuser@example.com')

    def test_token_chunker_splitting(self):
        # Create a sample long string
        sample_text = "This is a sentence that will be tokenized by the tiktoken sliding window chunker. " * 30
        
        # Test standard size and overlap
        chunks = split_text_into_chunks(sample_text, chunk_size=50, chunk_overlap=10)
        
        self.assertTrue(len(chunks) > 1)
        # Ensure none of the chunks are empty
        for chunk in chunks:
            self.assertTrue(len(chunk) > 0)
            
    def test_chunker_fallback_sliding_window(self):
        # Triggering character-based fallback by sending extremely large chunk overlap
        # split_text_into_chunks parameter filters should catch negative or oversized bounds
        sample_text = "Simple short string."
        chunks = split_text_into_chunks(sample_text, chunk_size=-10, chunk_overlap=30)
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0], sample_text)
