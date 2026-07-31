from django.contrib import admin
from .models import Chat, Message, MessageSource

class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    fields = ('role', 'content_preview', 'created_at')
    readonly_fields = ('role', 'content_preview', 'created_at')
    
    def content_preview(self, obj):
        if obj.content:
            return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
        return ""
    content_preview.short_description = 'Content Preview'

class ChatAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'user', 'created_at', 'updated_at')
    list_filter = ('created_at', 'updated_at')
    search_fields = ('title', 'user__email')
    inlines = (MessageInline,)

class MessageSourceInline(admin.TabularInline):
    model = MessageSource
    extra = 0

class MessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'chat', 'role', 'content_preview', 'created_at')
    list_filter = ('role', 'created_at')
    search_fields = ('content', 'chat__title', 'chat__user__email')
    inlines = (MessageSourceInline,)
    
    def content_preview(self, obj):
        if obj.content:
            return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
        return ""
    content_preview.short_description = 'Content Preview'

class MessageSourceAdmin(admin.ModelAdmin):
    list_display = ('id', 'message', 'chunk', 'score')
    list_filter = ('score',)
    search_fields = ('message__content', 'chunk__chunk_text')

admin.site.register(Chat, ChatAdmin)
admin.site.register(Message, MessageAdmin)
admin.site.register(MessageSource, MessageSourceAdmin)
