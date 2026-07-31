from django.db.models import Sum
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny

from documents.models import Document, DocumentChunk
from chat.models import Chat

class DashboardStatsView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        user = request.user
        
        # Gather metrics for current user
        total_documents = Document.objects.filter(user=user).count()
        total_chunks = DocumentChunk.objects.filter(document__user=user).count()
        total_chats = Chat.objects.filter(user=user).count()
        
        # Calculate file size storage
        storage_bytes = Document.objects.filter(user=user).aggregate(
            total_size=Sum('file_size')
        )['total_size'] or 0
        
        # Formulate human-readable storage sizes
        if storage_bytes >= 1024 * 1024:
            storage_used = f"{round(storage_bytes / (1024 * 1024), 2)} MB"
        else:
            storage_used = f"{round(storage_bytes / 1024, 2)} KB"

        return Response({
            "total_documents": total_documents,
            "total_chunks": total_chunks,
            "total_chats": total_chats,
            "storage_used": storage_used,
            "storage_bytes": storage_bytes
        })

class HealthCheckView(APIView):
    permission_classes = (AllowAny,)

    def get(self, request):
        return Response({"status": "healthy"}, status=200)
