import re
import unicodedata

def clean_text(text: str) -> str:
    """
    Cleans extracted text by:
    - Normalizing Unicode characters.
    - Stripping common page number artifacts (e.g. "Page X of Y", "[X]").
    - Stripping confidentiality or draft markers.
    - Removing horizontal divider lines (e.g. "---").
    - Replacing duplicate horizontal spaces with single spaces.
    - Preserving structural paragraphs (separated by double newlines).
    """
    if not text:
        return ""
    
    # Normalize unicode characters (NFKC)
    text = unicodedata.normalize('NFKC', text)
    
    # Split into lines to clean header/footer page patterns
    lines = text.split('\n')
    cleaned_lines = []
    
    for line in lines:
        stripped = line.strip()
        
        # Remove common page number patterns
        # e.g., "Page 5", "pg. 12", "Page 2 of 20", "1 / 4"
        if re.match(r'^(page|pg\.?)\s*\d+(\s*of\s*\d+)?$', stripped, re.IGNORECASE):
            continue
        # Standalone numbers or brackets e.g. "[12]" or "14" on a single line
        if re.match(r'^\[?\s*\d+\s*\]?$', stripped):
            continue
            
        # Common headers/footers markers
        if re.match(r'^(confidential|draft|do not distribute|all rights reserved)\.?$', stripped, re.IGNORECASE):
            continue
            
        # Lines consisting purely of dashes, stars, underscores, tildes (separators)
        if re.match(r'^[-=_*~#]{3,}$', stripped):
            continue
            
        cleaned_lines.append(line)
        
    # Reconstruct text
    text = '\n'.join(cleaned_lines)
    
    # Preserve paragraph divisions (represented by blank lines or multiple newlines)
    paragraphs = re.split(r'\n\s*\n', text)
    cleaned_paragraphs = []
    
    for p in paragraphs:
        # Collapse multiple horizontal whitespaces/single newlines into a single space
        p_clean = re.sub(r'[ \t\r\f]+', ' ', p)
        p_clean = re.sub(r'\n', ' ', p_clean)
        # Normalize double spaces
        p_clean = re.sub(r'\s+', ' ', p_clean).strip()
        if p_clean:
            cleaned_paragraphs.append(p_clean)
            
    return '\n\n'.join(cleaned_paragraphs)
