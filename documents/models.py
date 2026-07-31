import uuid
from django.db import models
from django.conf import settings
from pgvector.django import VectorField

class Document(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='documents')
    name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=50)  # e.g., 'pdf', 'docx', 'txt', 'url', 'image', 'video'
    file = models.FileField(upload_to='documents/', blank=True, null=True)
    file_url = models.URLField(max_length=1024, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    error_message = models.TextField(blank=True, null=True)
    page_count = models.IntegerField(default=0)
    chunk_count = models.IntegerField(default=0)
    file_size = models.IntegerField(default=0)  # size in bytes
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

class DocumentChunk(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='chunks')
    chunk_text = models.TextField()
    embedding = VectorField(dimensions=1536)  # text-embedding-3-small dimension size
    page_number = models.IntegerField(null=True, blank=True)
    metadata = models.JSONField(default=dict)

    def __str__(self):
        return f"Chunk {self.id} (Page {self.page_number}) of {self.document.name}"
