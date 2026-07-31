import os
import fitz  # PyMuPDF
import docx
import requests
import trafilatura
from bs4 import BeautifulSoup
from PIL import Image
import pytesseract
import openai
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

def extract_pdf(file_path) -> list[dict]:
    """Extracts text page-by-page from PDF using PyMuPDF."""
    pages = []
    try:
        doc = fitz.open(file_path)
        for i, page in enumerate(doc):
            text = page.get_text()
            pages.append({
                'text': text,
                'page_number': i + 1
            })
        doc.close()
    except Exception as e:
        logger.error(f"Error parsing PDF: {e}")
        raise ValueError(f"Failed to parse PDF: {e}")
    return pages

def extract_docx(file_path) -> list[dict]:
    """Extracts text from DOCX, grouping paragraphs into logical pages."""
    pages = []
    try:
        doc = docx.Document(file_path)
        current_text = []
        page_num = 1
        
        # Group every 10 paragraphs as a logical page
        for p in doc.paragraphs:
            stripped = p.text.strip()
            if stripped:
                current_text.append(stripped)
            if len(current_text) >= 10:
                pages.append({
                    'text': '\n'.join(current_text),
                    'page_number': page_num
                })
                current_text = []
                page_num += 1
                
        if current_text:
            pages.append({
                'text': '\n'.join(current_text),
                'page_number': page_num
            })
    except Exception as e:
        logger.error(f"Error parsing DOCX: {e}")
        raise ValueError(f"Failed to parse DOCX: {e}")
    return pages

def extract_url(url) -> list[dict]:
    """Extracts main body text from URL using Trafilatura or BeautifulSoup."""
    try:
        # Attempt boilerplate extraction using trafilatura
        downloaded = trafilatura.fetch_url(url)
        if downloaded:
            text = trafilatura.extract(downloaded)
            if text:
                return [{'text': text, 'page_number': 1}]
        
        # Fallback to BeautifulSoup scraping
        response = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        # Remove script, style, head, nav, footer
        for element in soup(["script", "style", "nav", "footer", "header"]):
            element.decompose()
            
        text = soup.get_text(separator='\n')
        # Clean extra white spaces inside the block
        text_lines = [line.strip() for line in text.split('\n') if line.strip()]
        cleaned_text = '\n'.join(text_lines)
        
        return [{'text': cleaned_text, 'page_number': 1}]
    except Exception as e:
        logger.error(f"Error parsing URL: {e}")
        raise ValueError(f"Failed to parse URL: {e}")

def extract_image(file_path) -> list[dict]:
    """Extracts text from images using Tesseract OCR."""
    try:
        img = Image.open(file_path)
        # Use pytesseract to OCR text
        text = pytesseract.image_to_string(img)
        return [{'text': text, 'page_number': 1}]
    except Exception as e:
        logger.error(f"Error running OCR on image: {e}")
        raise ValueError(f"Tesseract OCR failed. Make sure tesseract-ocr is installed: {e}")

def extract_video(file_path, api_key=None) -> list[dict]:
    """Transcribes audio/video files using OpenAI Whisper API."""
    key = api_key or getattr(settings, 'OPENAI_API_KEY', '')
    if not key:
        logger.warning("OpenAI API Key not set. Returning a mock transcription.")
        return [{'text': "[Mock Transcription: Please configure your OpenAI API key in Settings to transcribe video/audio files.]", 'page_number': 1}]
    
    try:
        client = openai.OpenAI(api_key=key)
        # Open audio file in binary mode
        with open(file_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file
            )
        return [{'text': transcript.text, 'page_number': 1}]
    except Exception as e:
        logger.error(f"Error running Whisper transcription: {e}")
        raise ValueError(f"Whisper transcription failed: {e}")

def extract_txt(file_path) -> list[dict]:
    """Reads raw text files directly."""
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            text = f.read()
        return [{'text': text, 'page_number': 1}]
    except Exception as e:
        logger.error(f"Error reading TXT: {e}")
        raise ValueError(f"Failed to read TXT: {e}")

def parse_document(file_path, file_type, api_key=None) -> list[dict]:
    """
    Unified extraction router.
    Returns: list of dicts with keys 'text' and 'page_number'.
    """
    ft = file_type.lower()
    if ft == 'pdf':
        return extract_pdf(file_path)
    elif ft in ['doc', 'docx']:
        return extract_docx(file_path)
    elif ft == 'url':
        return extract_url(file_path) # file_path will contain the URL string
    elif ft in ['png', 'jpg', 'jpeg', 'bmp', 'tiff', 'gif', 'image']:
        return extract_image(file_path)
    elif ft in ['mp3', 'wav', 'mp4', 'm4a', 'webm', 'ogg', 'mpeg', 'video', 'audio']:
        return extract_video(file_path, api_key)
    else:
        # Fallback to plain text
        return extract_txt(file_path)
