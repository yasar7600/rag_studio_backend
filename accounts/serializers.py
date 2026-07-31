from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import UserSettings

User = get_user_model()

class UserRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6, style={'input_type': 'password'})

    class Meta:
        model = User
        fields = ('id', 'email', 'password', 'first_name', 'last_name')

    def create(self, validated_data):
        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )
        return user

class UserSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserSettings
        fields = (
            'llm_provider', 
            'llm_model', 
            'embedding_provider', 
            'chunk_size', 
            'chunk_overlap', 
            'top_k', 
            'temperature', 
            'openai_api_key',
            'gemini_api_key'
        )
        extra_kwargs = {
            'openai_api_key': {'write_only': True, 'required': False},
            'gemini_api_key': {'write_only': True, 'required': False}
        }

class UserSerializer(serializers.ModelSerializer):
    settings = UserSettingsSerializer(read_only=True)
    has_api_key = serializers.SerializerMethodField()
    has_openai_key = serializers.SerializerMethodField()
    has_gemini_key = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'settings', 'has_api_key', 'has_openai_key', 'has_gemini_key')

    def get_has_api_key(self, obj):
        return bool(obj.settings.openai_api_key) or bool(obj.settings.gemini_api_key)

    def get_has_openai_key(self, obj):
        return bool(obj.settings.openai_api_key)

    def get_has_gemini_key(self, obj):
        return bool(obj.settings.gemini_api_key)
