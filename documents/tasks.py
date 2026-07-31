import os
import tempfile
import logging
from celery import shared_task
from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.db import transaction

from core.utils import clean_text
from embeddings.factory import get_embedding_provider
from .models import Document, DocumentChunk
from .parsers import parse_document
from .chunker import split_text_into_chunks

logger = logging.getLogger(__name__)
User = get_user_model()

@shared_task(bind=True, max_retries=3)
def process_document_task(self, document_id):
    """
    Asynchronously processes a document:
    1. Extracts text from file or URL.
    2. Cleans text using core normalization.
    3. Splits text into overlapping token-based chunks.
    4. Generates vector embeddings for all chunks in batches.
    5. Saves chunks with embeddings to PostgreSQL pgvector.
    """
    logger.info(f"Starting async processing for document: {document_id}")
    
    try:
        document = Document.objects.get(id=document_id)
    except Document.DoesNotExist:
        logger.error(f"Document with ID {document_id} not found.")
        return
        
    # Update status to processing
    document.status = 'PROCESSING'
    document.error_message = None
    document.save()
    
    temp_file_path = None
    is_temp = False
    
    try:
        user_settings = document.user.settings
        chunk_size = user_settings.chunk_size
        chunk_overlap = user_settings.chunk_overlap
        openai_key = user_settings.openai_api_key
        
        # 1. Resolve content source
        if document.file_type == 'url':
            content_source = document.file_url
        else:
            # Check if using remote storage (like S3) or local
            try:
                # If file exists locally on disk
                content_source = document.file.path
            except NotImplementedError:
                # Remote storage (e.g. S3). Copy to temporary file for parsing
                file_name = os.path.basename(document.file.name)
                temp_dir = tempfile.gettempdir()
                temp_file_path = os.path.join(temp_dir, f"rag_{document.id}_{file_name}")
                
                logger.info(f"Downloading remote file {document.file.name} to temp path {temp_file_path}")
                with default_storage.open(document.file.name, 'rb') as s3_file:
                    with open(temp_file_path, 'wb') as local_file:
                        local_file.write(s3_file.read())
                
                content_source = temp_file_path
                is_temp = True

        # 2. Extract text page-by-page
        logger.info(f"Parsing document text from source: {content_source}")
        raw_pages = parse_document(content_source, document.file_type, openai_key)
        
        # Count pages
        page_count = len(raw_pages)
        document.page_count = page_count
        
        # 3. Clean and chunk
        processed_chunks_data = []
        for page_data in raw_pages:
            raw_text = page_data['text']
            page_num = page_data['page_number']
            
            # Clean text
            cleaned = clean_text(raw_text)
            if not cleaned:
                continue
                
            # Chunk text
            chunks = split_text_into_chunks(cleaned, chunk_size, chunk_overlap)
            for c in chunks:
                processed_chunks_data.append({
                    'text': c,
                    'page': page_num,
                })
                
        if not processed_chunks_data:
            raise ValueError("No text could be extracted or cleaned from the document.")

        # 4. Generate Embeddings (in batches to optimize API hits)
        logger.info(f"Generating embeddings for {len(processed_chunks_data)} chunks...")
        embedder = get_embedding_provider(user_settings)
        
        chunk_texts = [c['text'] for c in processed_chunks_data]
        embeddings = embedder.embed_documents(chunk_texts)
        
        # 5. Store in database (with transaction block)
        with transaction.atomic():
            # Clear any existing chunks (re-processing safety)
            DocumentChunk.objects.filter(document=document).delete()
            
            chunks_to_create = []
            for i, chunk_data in enumerate(processed_chunks_data):
                chunks_to_create.append(
                    DocumentChunk(
                        document=document,
                        chunk_text=chunk_data['text'],
                        embedding=embeddings[i],
                        page_number=chunk_data['page'],
                        metadata={
                            'document_name': document.name,
                            'file_type': document.file_type,
                            'char_count': len(chunk_data['text'])
                        }
                    )
                )
            
            # Bulk create chunks
            DocumentChunk.objects.bulk_create(chunks_to_create)
            
        # Update Document stats
        document.chunk_count = len(processed_chunks_data)
        document.status = 'COMPLETED'
        document.save()
        logger.info(f"Document processing completed successfully: {document_id}")
        
    except Exception as e:
        logger.error(f"Failed to process document {document_id}: {str(e)}", exc_info=True)
        document.status = 'FAILED'
        document.error_message = str(e)[:500]  # truncate error message if needed
        document.save()
        
    finally:
        # Cleanup temp files
        if is_temp and temp_file_path and os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
                logger.info(f"Cleaned up temp file {temp_file_path}")
            except Exception as e:
                logger.warning(f"Failed to delete temp file {temp_file_path}: {e}")
