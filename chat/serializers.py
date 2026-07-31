from rest_framework import serializers
from .models import Chat, Message, MessageSource
from documents.models import DocumentChunk

class DocumentChunkMetadataSerializer(serializers.ModelSerializer):
    document_name = serializers.CharField(source='document.name')
    file_type = serializers.CharField(source='document.file_type')

    class Meta:
        model = DocumentChunk
        fields = ('id', 'document_name', 'file_type', 'page_number', 'chunk_text')

class MessageSourceSerializer(serializers.ModelSerializer):
    chunk = DocumentChunkMetadataSerializer(read_only=True)
    score = serializers.SerializerMethodField()

    class Meta:
        model = MessageSource
        fields = ('id', 'chunk', 'score')

    def get_score(self, obj):
        import math
        val = obj.score
        if val is None or math.isnan(val) or math.isinf(val):
            return 0.0
        return val

class MessageSerializer(serializers.ModelSerializer):
    sources = MessageSourceSerializer(many=True, read_only=True)

    class Meta:
        model = Message
        fields = ('id', 'role', 'content', 'created_at', 'sources')
        read_only_fields = ('id', 'created_at', 'sources')

class ChatSerializer(serializers.ModelSerializer):
    messages_count = serializers.SerializerMethodField()

    class Meta:
        model = Chat
        fields = ('id', 'title', 'messages_count', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_messages_count(self, obj):
        return obj.messages.count()

class ChatDetailSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(many=True, read_only=True)

    class Meta:
        model = Chat
        fields = ('id', 'title', 'messages', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')
