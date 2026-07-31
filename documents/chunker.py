import tiktoken
import logging

logger = logging.getLogger(__name__)

def split_text_into_chunks(text: str, chunk_size: int = 700, chunk_overlap: int = 120) -> list[str]:
    """
    Splits text into chunks of specified token counts (using tiktoken).
    Falls back to character-based estimation if tiktoken fails.
    """
    if not text.strip():
        return []

    # Safeguard parameters
    if chunk_size <= 0:
        chunk_size = 700
    if chunk_overlap >= chunk_size or chunk_overlap < 0:
        chunk_overlap = int(chunk_size * 0.15)  # default 15% overlap

    try:
        encoding = tiktoken.get_encoding("cl100k_base")
    except Exception as e:
        logger.warning(f"Could not load tiktoken encoding 'cl100k_base': {e}. Falling back to character-based estimation.")
        encoding = None

    if encoding:
        tokens = encoding.encode(text)
        num_tokens = len(tokens)
        chunks = []
        
        i = 0
        while i < num_tokens:
            chunk_tokens = tokens[i:i + chunk_size]
            chunks.append(encoding.decode(chunk_tokens))
            
            # If we reach the end of the text, stop
            if i + chunk_size >= num_tokens:
                break
                
            # Slide window forward
            i += (chunk_size - chunk_overlap)
            
        return chunks
    else:
        # Fallback: estimate 4 characters per token
        char_size = chunk_size * 4
        char_overlap = chunk_overlap * 4
        num_chars = len(text)
        chunks = []
        
        i = 0
        while i < num_chars:
            chunks.append(text[i:i + char_size])
            if i + char_size >= num_chars:
                break
            i += (char_size - char_overlap)
            
        return chunks
