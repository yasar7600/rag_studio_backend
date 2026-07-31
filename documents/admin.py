from django.contrib import admin
from .models import Document, DocumentChunk

class DocumentChunkInline(admin.TabularInline):
    model = DocumentChunk
    extra = 0
    fields = ('page_number', 'chunk_text_preview')
    readonly_fields = ('chunk_text_preview',)
    
    def chunk_text_preview(self, obj):
        if obj.chunk_text:
            return obj.chunk_text[:100] + '...' if len(obj.chunk_text) > 100 else obj.chunk_text
        return ""
    chunk_text_preview.short_description = 'Text Preview'

class DocumentAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'file_type', 'status', 'page_count', 'chunk_count', 'created_at')
    list_filter = ('file_type', 'status', 'created_at')
    search_fields = ('name', 'user__email')
    inlines = (DocumentChunkInline,)

class DocumentChunkAdmin(admin.ModelAdmin):
    list_display = ('id', 'document', 'page_number', 'chunk_text_preview')
    list_filter = ('document__file_type', 'document')
    search_fields = ('chunk_text', 'document__name')
    
    def chunk_text_preview(self, obj):
        if obj.chunk_text:
            return obj.chunk_text[:100] + '...' if len(obj.chunk_text) > 100 else obj.chunk_text
        return ""
    chunk_text_preview.short_description = 'Text Preview'

admin.site.register(Document, DocumentAdmin)
admin.site.register(DocumentChunk, DocumentChunkAdmin)
