"""
Document ingestion service for processing PDFs and images with OCR support.
Handles text extraction, OCR when needed, and prepares documents for chunking.
"""

import os
import io
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import logging
from dotenv import load_dotenv
from pathlib import Path

# --- Load environment variables from infra/.env ---
env_path = Path(__file__).resolve().parent.parent / "infra" / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    print(f"⚠️  Warning: .env file not found at {env_path}")

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

try:
    from pdf2image import convert_from_path, convert_from_bytes
    from PIL import Image
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False

try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentIngestionService:
    """Service for ingesting and processing documents."""
    
    def __init__(
        self,
        ocr_enabled: bool = True,
        ocr_lang: str = 'eng',
        tesseract_cmd: Optional[str] = None
    ):
        """
        Initialize the ingestion service.
        
        Args:
            ocr_enabled: Whether to enable OCR for scanned documents
            ocr_lang: Tesseract language code (e.g., 'eng', 'eng+fra')
            tesseract_cmd: Path to tesseract executable (if not in PATH)
        """
        self.ocr_enabled = ocr_enabled and TESSERACT_AVAILABLE
        self.ocr_lang = ocr_lang
        
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        
        if not PYMUPDF_AVAILABLE:
            logger.warning("PyMuPDF not available. PDF text extraction will be limited.")
        if not PDF2IMAGE_AVAILABLE:
            logger.warning("pdf2image not available. OCR for PDFs will be limited.")
        if not TESSERACT_AVAILABLE and ocr_enabled:
            logger.warning("pytesseract not available. OCR will be disabled.")
    
    def ingest_file(
        self,
        file_path: str,
        file_type: Optional[str] = None
    ) -> Dict[str, any]:
        """
        Ingest a file and extract text.
        
        Args:
            file_path: Path to the file
            file_type: Optional file type hint ('pdf', 'image', 'text')
            
        Returns:
            Dictionary with 'text', 'metadata', and 'pages' information
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Auto-detect file type if not provided
        if not file_type:
            file_type = self._detect_file_type(path)
        
        logger.info(f"Ingesting {file_type} file: {file_path}")
        
        if file_type == 'pdf':
            return self._ingest_pdf(file_path)
        elif file_type in ['image', 'jpg', 'jpeg', 'png', 'tiff', 'bmp']:
            return self._ingest_image(file_path)
        elif file_type == 'text':
            return self._ingest_text(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
    
    def ingest_bytes(
        self,
        file_bytes: bytes,
        filename: str,
        file_type: Optional[str] = None
    ) -> Dict[str, any]:
        """
        Ingest file from bytes (useful for API uploads).
        
        Args:
            file_bytes: File content as bytes
            filename: Original filename
            file_type: Optional file type hint
            
        Returns:
            Dictionary with 'text', 'metadata', and 'pages' information
        """
        if not file_type:
            file_type = self._detect_file_type(Path(filename))
        
        logger.info(f"Ingesting {file_type} file from bytes: {filename}")
        
        if file_type == 'pdf':
            return self._ingest_pdf_bytes(file_bytes, filename)
        elif file_type in ['image', 'jpg', 'jpeg', 'png', 'tiff', 'bmp']:
            return self._ingest_image_bytes(file_bytes, filename)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
    
    def _detect_file_type(self, path: Path) -> str:
        """Detect file type from extension."""
        ext = path.suffix.lower().lstrip('.')
        
        if ext == 'pdf':
            return 'pdf'
        elif ext in ['jpg', 'jpeg', 'png', 'tiff', 'tif', 'bmp', 'gif']:
            return 'image'
        elif ext in ['txt', 'md']:
            return 'text'
        else:
            return ext
    
    def _ingest_pdf(self, file_path: str) -> Dict[str, any]:
        """Extract text from PDF file."""
        if not PYMUPDF_AVAILABLE:
            raise ImportError("PyMuPDF is required for PDF processing")
        
        doc = fitz.open(file_path)
        pages_text = []
        full_text = []
        
        for page_num, page in enumerate(doc, 1):
            text = page.get_text()
            
            # If text extraction yields little/no text, try OCR
            if len(text.strip()) < 50 and self.ocr_enabled:
                logger.info(f"Low text content on page {page_num}, attempting OCR...")
                text = self._ocr_pdf_page(page)
            
            pages_text.append({
                'page_number': page_num,
                'text': text,
                'char_count': len(text)
            })
            full_text.append(text)
        
        doc.close()
        
        combined_text = '\n\n'.join(full_text)
        
        return {
            'text': combined_text,
            'pages': pages_text,
            'metadata': {
                'file_path': file_path,
                'file_type': 'pdf',
                'total_pages': len(pages_text),
                'total_chars': len(combined_text)
            }
        }
    
    def _ingest_pdf_bytes(self, file_bytes: bytes, filename: str) -> Dict[str, any]:
        """Extract text from PDF bytes."""
        if not PYMUPDF_AVAILABLE:
            raise ImportError("PyMuPDF is required for PDF processing")
        
        doc = fitz.open(stream=file_bytes, filetype='pdf')
        pages_text = []
        full_text = []
        
        for page_num, page in enumerate(doc, 1):
            text = page.get_text()
            
            if len(text.strip()) < 50 and self.ocr_enabled:
                logger.info(f"Low text content on page {page_num}, attempting OCR...")
                text = self._ocr_pdf_page(page)
            
            pages_text.append({
                'page_number': page_num,
                'text': text,
                'char_count': len(text)
            })
            full_text.append(text)
        
        doc.close()
        
        combined_text = '\n\n'.join(full_text)
        
        return {
            'text': combined_text,
            'pages': pages_text,
            'metadata': {
                'filename': filename,
                'file_type': 'pdf',
                'total_pages': len(pages_text),
                'total_chars': len(combined_text)
            }
        }
    
    def _ocr_pdf_page(self, page) -> str:
        """Perform OCR on a PDF page."""
        if not PDF2IMAGE_AVAILABLE or not TESSERACT_AVAILABLE:
            logger.warning("OCR dependencies not available")
            return ""
        
        try:
            # Convert page to image
            pix = page.get_pixmap()
            img_data = pix.tobytes("png")
            image = Image.open(io.BytesIO(img_data))
            
            # Perform OCR
            text = pytesseract.image_to_string(image, lang=self.ocr_lang)
            return text
        except Exception as e:
            logger.error(f"OCR failed: {e}")
            return ""
    
    def _ingest_image(self, file_path: str) -> Dict[str, any]:
        """Extract text from image file using OCR."""
        if not TESSERACT_AVAILABLE:
            raise ImportError("pytesseract is required for image processing")
        
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image, lang=self.ocr_lang)
            
            return {
                'text': text,
                'pages': [{
                    'page_number': 1,
                    'text': text,
                    'char_count': len(text)
                }],
                'metadata': {
                    'file_path': file_path,
                    'file_type': 'image',
                    'total_pages': 1,
                    'total_chars': len(text)
                }
            }
        except Exception as e:
            logger.error(f"Image processing failed: {e}")
            raise
    
    def _ingest_image_bytes(self, file_bytes: bytes, filename: str) -> Dict[str, any]:
        """Extract text from image bytes using OCR."""
        if not TESSERACT_AVAILABLE:
            raise ImportError("pytesseract is required for image processing")
        
        try:
            image = Image.open(io.BytesIO(file_bytes))
            text = pytesseract.image_to_string(image, lang=self.ocr_lang)
            
            return {
                'text': text,
                'pages': [{
                    'page_number': 1,
                    'text': text,
                    'char_count': len(text)
                }],
                'metadata': {
                    'filename': filename,
                    'file_type': 'image',
                    'total_pages': 1,
                    'total_chars': len(text)
                }
            }
        except Exception as e:
            logger.error(f"Image processing failed: {e}")
            raise
    
    def _ingest_text(self, file_path: str) -> Dict[str, any]:
        """Read text file directly."""
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        return {
            'text': text,
            'pages': [{
                'page_number': 1,
                'text': text,
                'char_count': len(text)
            }],
            'metadata': {
                'file_path': file_path,
                'file_type': 'text',
                'total_pages': 1,
                'total_chars': len(text)
            }
        }

