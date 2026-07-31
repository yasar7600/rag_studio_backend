from rest_framework import generics, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from pgvector.django import CosineDistance

from accounts.models import UserSettings
from embeddings.factory import get_embedding_provider
from documents.models import DocumentChunk, Document
from .models import Chat, Message, MessageSource
from .serializers import ChatSerializer, ChatDetailSerializer, MessageSerializer
from .llm_factory import get_llm_provider

class ChatListCreateView(generics.ListCreateAPIView):
    serializer_class = ChatSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return Chat.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class ChatDetailView(generics.RetrieveDestroyAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get_serializer_class(self):
        if self.request.method == 'GET':
            return ChatDetailSerializer
        return ChatSerializer

    def get_queryset(self):
        return Chat.objects.filter(user=self.request.user)

class SendMessageView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        user = request.user
        chat = get_object_or_404(Chat, id=pk, user=user)
        
        content = request.data.get('content')
        document_ids = request.data.get('document_ids', []) # optional list of UUID strings
        
        if not content or not content.strip():
            return Response(
                {"detail": "Message content cannot be empty."}, 
                status=status.HTTP_400_BAD_REQUEST
            )
            
        # 1. Save User's Message
        user_message = Message.objects.create(
            chat=chat,
            role='user',
            content=content
        )
        
        # Get active user settings
        user_settings = user.settings
        top_k = user_settings.top_k
        
        # 2. Get Embedding for the query
        embedder = get_embedding_provider(user_settings)
        query_embedding = embedder.embed_query(content)
        
        # 3. Perform Similarity Search
        # Filter chunks by user's documents
        chunks_queryset = DocumentChunk.objects.filter(document__user=user)
        
        # If user explicitly selected documents to chat with, filter by them
        if document_ids:
            chunks_queryset = chunks_queryset.filter(document_id__in=document_ids)
            
        # Annotate with cosine distance and order (lower distance = higher similarity)
        # CosineDistance is 1 - CosineSimilarity.
        retrieved_chunks = chunks_queryset.annotate(
            distance=CosineDistance('embedding', query_embedding)
        ).order_by('distance')[:top_k]
        
        # Convert to list to iterate
        retrieved_chunks = list(retrieved_chunks)
        
        # 4. Build Context Snippets
        context_parts = []
        for i, chunk in enumerate(retrieved_chunks):
            doc_name = chunk.document.name
            page_info = f"Page {chunk.page_number}" if chunk.page_number else "N/A"
            context_parts.append(
                f"[Source {i+1}] {doc_name} ({page_info})\n"
                f"Content: {chunk.chunk_text}\n"
                f"---"
            )
            
        context_string = "\n\n".join(context_parts)
        
        # 5. Retrieve Conversation History (excluding current message)
        # Fetch last 10 messages for contextual continuity
        past_messages = chat.messages.exclude(id=user_message.id).order_by('-created_at')[:10]
        history = []
        for m in reversed(past_messages):
            history.append({
                'role': m.role,
                'content': m.content
            })
            
        # 6. Build Prompts
        system_prompt = (
            "You are RAG Studio Assistant, a NotebookLM-style AI helper. "
            "You are designed to answer user questions using the snippets of documents provided below. "
            "Follow these strict directives:\n"
            "1. Base your answer only on the provided context snippets.\n"
            "2. When you use facts from a source, cite the source by adding its marker (e.g. [Source 1], [Source 2]) at the end of the sentence or block.\n"
            "3. If the answer cannot be determined from the documents, state clearly: 'I cannot find this information in the uploaded documents.' "
            "Do not use external knowledge to fabricate answers."
        )
        
        prompt = (
            f"Context Snippets:\n"
            f"======================\n"
            f"{context_string}\n"
            f"======================\n\n"
            f"User Question: {content}\n"
        )
        
        # 7. Orchestrate LLM Call
        llm = get_llm_provider(user_settings)
        assistant_reply = llm.generate_response(
            prompt=prompt,
            system_prompt=system_prompt,
            history=history
        )
        
        # 8. Save Assistant's Message
        assistant_message = Message.objects.create(
            chat=chat,
            role='assistant',
            content=assistant_reply
        )
        
        # 9. Save citations / message sources
        sources_to_create = []
        import math
        for chunk in retrieved_chunks:
            # Distance is 1 - CosineSimilarity. CosineSimilarity = 1 - Distance
            raw_distance = getattr(chunk, 'distance', 1.0)
            if raw_distance is None or math.isnan(raw_distance) or math.isinf(raw_distance):
                score = 0.0
            else:
                score = round(1.0 - raw_distance, 4)
                if math.isnan(score) or math.isinf(score):
                    score = 0.0
            sources_to_create.append(
                MessageSource(
                    message=assistant_message,
                    chunk=chunk,
                    score=score
                )
            )
            
        if sources_to_create:
            MessageSource.objects.bulk_create(sources_to_create)
            
        # Update chat's updated_at timestamp
        chat.save()
        
        # 10. Return Serialized Response
        serializer = MessageSerializer(assistant_message)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
