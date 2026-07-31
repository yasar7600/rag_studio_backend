from rest_framework import serializers
from .models import Document

class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = (
            'id', 
            'name', 
            'file_type', 
            'file', 
            'file_url', 
            'status', 
            'error_message', 
            'page_count', 
            'chunk_count', 
            'file_size', 
            'created_at'
        )
        read_only_fields = (
            'id', 
            'name',
            'file_type',
            'status', 
            'error_message', 
            'page_count', 
            'chunk_count', 
            'file_size', 
            'created_at'
        )

    def validate(self, attrs):
        # Ensure either file is uploaded OR file_url is provided, but not both or neither.
        file = attrs.get('file')
        file_url = attrs.get('file_url')
        
        if not file and not file_url:
            raise serializers.ValidationError("Either a file upload or a website URL is required.")
        if file and file_url:
            raise serializers.ValidationError("You cannot provide both a file and a website URL.")
            
        return attrs
