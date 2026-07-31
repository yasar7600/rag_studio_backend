import os
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from .models import Document
from .serializers import DocumentSerializer
from .tasks import process_document_task

class DocumentListCreateView(generics.ListCreateAPIView):
    serializer_class = DocumentSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        # Only list documents belonging to current authenticated user
        return Document.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        user = self.request.user
        file = self.request.FILES.get('file')
        file_url = self.request.data.get('file_url')
        
        if file_url:
            # Process URL scrape target
            name = file_url
            file_type = 'url'
            file_size = 0
            
            # Simple clean up of URL name
            if file_url.startswith(('http://', 'https://')):
                parts = file_url.split('/')
                if len(parts) > 2:
                    name = f"URL: {parts[2]}" + ("/" + parts[-1] if parts[-1] else "")
            
            document = serializer.save(
                user=user,
                name=name,
                file_type=file_type,
                file_size=file_size,
                status='PENDING'
            )
        else:
            # Process uploaded file
            name = file.name
            _, ext = os.path.splitext(name)
            file_type = ext.lower().replace('.', '')
            file_size = file.size
            
            document = serializer.save(
                user=user,
                name=name,
                file_type=file_type,
                file_size=file_size,
                status='PENDING'
            )
            
        # Trigger Celery task asynchronously
        transaction_on_commit = lambda: process_document_task.delay(str(document.id))
        from django.db import transaction
        transaction.on_commit(transaction_on_commit)
        
        # If we are not in a transaction, let's fall back to direct delay to make it test/dev friendly
        if not transaction.get_connection().in_atomic_block:
            process_document_task.delay(str(document.id))
            
class DocumentDetailView(generics.RetrieveAPIView):
    serializer_class = DocumentSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return Document.objects.filter(user=self.request.user)

class DocumentDestroyView(generics.DestroyAPIView):
    serializer_class = DocumentSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return Document.objects.filter(user=self.request.user)

    def perform_destroy(self, instance):
        # If document contains a local file, we can optionally delete it
        if instance.file:
            try:
                instance.file.delete(save=False)
            except Exception:
                pass
        instance.delete()
