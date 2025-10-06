# app/utils/document_processor.py
# Handles extraction of text from various document formats

import os
import pytesseract
from PIL import Image
from pypdf import PdfReader
from docx import Document
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure Tesseract path
tesseract_path = os.getenv('TESSERACT_PATH')
if tesseract_path and os.path.exists(tesseract_path):
    pytesseract.pytesseract.tesseract_cmd = tesseract_path

class DocumentProcessor:
    """Handles extraction and processing of various document formats"""
    
    def __init__(self):
        """Initialize the document processor"""
        self.supported_formats = {
            'pdf': self.process_pdf,
            'docx': self.process_docx,
            'doc': self.process_docx,
            'txt': self.process_txt,
            'png': self.process_image,
            'jpg': self.process_image,
            'jpeg': self.process_image
        }
        print("✓ Document Processor initialized")
    
    def process_file(self, file_path: str) -> Dict[str, any]:
        """
        Process a file and extract text content
        
        Args:
            file_path: Path to the file to process
            
        Returns:
            Dictionary containing extracted text and metadata
        """
        try:
            # Get file extension
            file_ext = file_path.split('.')[-1].lower()
            
            # Check if format is supported
            if file_ext not in self.supported_formats:
                return {
                    'success': False,
                    'error': f'Unsupported file format: {file_ext}'
                }
            
            # Process file based on type
            processor = self.supported_formats[file_ext]
            result = processor(file_path)
            
            return {
                'success': True,
                'file_path': file_path,
                'file_type': file_ext,
                'content': result['content'],
                'metadata': result.get('metadata', {}),
                'page_count': result.get('page_count', 1)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def process_pdf(self, file_path: str) -> Dict[str, any]:
        """
        Extract text from PDF file
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Dictionary with extracted content and metadata
        """
        try:
            reader = PdfReader(file_path)
            
            # Extract text from all pages
            text_content = []
            for page_num, page in enumerate(reader.pages, 1):
                text = page.extract_text()
                if text.strip():
                    text_content.append({
                        'page': page_num,
                        'content': text.strip()
                    })
            
            # Combine all text
            combined_text = '\n\n'.join([p['content'] for p in text_content])
            
            return {
                'content': combined_text,
                'page_count': len(reader.pages),
                'metadata': {
                    'pages': text_content,
                    'total_pages': len(reader.pages)
                }
            }
            
        except Exception as e:
            raise Exception(f"Error processing PDF: {str(e)}")
    
    def process_docx(self, file_path: str) -> Dict[str, any]:
        """
        Extract text from DOCX file
        
        Args:
            file_path: Path to DOCX file
            
        Returns:
            Dictionary with extracted content and metadata
        """
        try:
            doc = Document(file_path)
            
            # Extract text from paragraphs
            paragraphs = []
            for para in doc.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text.strip())
            
            # Extract text from tables
            tables_text = []
            for table in doc.tables:
                for row in table.rows:
                    row_text = [cell.text.strip() for cell in row.cells]
                    tables_text.append(' | '.join(row_text))
            
            # Combine all content
            combined_text = '\n\n'.join(paragraphs)
            if tables_text:
                combined_text += '\n\nTables:\n' + '\n'.join(tables_text)
            
            return {
                'content': combined_text,
                'page_count': 1,
                'metadata': {
                    'paragraphs': len(paragraphs),
                    'tables': len(doc.tables)
                }
            }
            
        except Exception as e:
            raise Exception(f"Error processing DOCX: {str(e)}")
    
    def process_txt(self, file_path: str) -> Dict[str, any]:
        """
        Extract text from plain text file
        
        Args:
            file_path: Path to TXT file
            
        Returns:
            Dictionary with extracted content and metadata
        """
        try:
            # Try UTF-8 first, then fallback to other encodings
            encodings = ['utf-8', 'utf-16', 'latin-1', 'cp1252']
            text = None
            used_encoding = 'utf-8'
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        text = f.read()
                    used_encoding = encoding
                    break
                except (UnicodeDecodeError, UnicodeError):
                    continue
            
            if text is None:
                # Last resort: read with errors='ignore'
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    text = f.read()
                used_encoding = 'utf-8 (with errors ignored)'
            
            return {
                'content': text.strip(),
                'page_count': 1,
                'metadata': {
                    'file_size': len(text),
                    'encoding': used_encoding,
                    'line_count': len(text.split('\n'))
                }
            }
            
        except Exception as e:
            raise Exception(f"Error processing TXT: {str(e)}")
    
    def process_image(self, file_path: str) -> Dict[str, any]:
        """
        Extract text from image using OCR
        
        Args:
            file_path: Path to image file
            
        Returns:
            Dictionary with extracted content and metadata
        """
        try:
            # Open image
            image = Image.open(file_path)
            
            # Perform OCR
            text = pytesseract.image_to_string(image)
            
            # Get image metadata
            width, height = image.size
            
            return {
                'content': text.strip(),
                'page_count': 1,
                'metadata': {
                    'width': width,
                    'height': height,
                    'format': image.format,
                    'mode': image.mode
                }
            }
            
        except Exception as e:
            raise Exception(f"Error processing image: {str(e)}")
    
    def chunk_text(self, text: str, chunk_size: int = 512, 
                   overlap: int = 50) -> List[str]:
        """
        Split text into overlapping chunks for embedding
        
        Args:
            text: Text to split
            chunk_size: Maximum characters per chunk
            overlap: Number of characters to overlap between chunks
            
        Returns:
            List of text chunks
        """
        if not text or len(text) <= chunk_size:
            return [text] if text else []
        
        chunks = []
        start = 0
        
        while start < len(text):
            # Get chunk
            end = start + chunk_size
            chunk = text[start:end]
            
            # Try to break at sentence boundary
            if end < len(text):
                last_period = chunk.rfind('.')
                last_newline = chunk.rfind('\n')
                break_point = max(last_period, last_newline)
                
                if break_point > chunk_size * 0.5:
                    chunk = chunk[:break_point + 1]
                    end = start + break_point + 1
            
            chunks.append(chunk.strip())
            start = end - overlap
        
        return [c for c in chunks if c]

# Singleton instance
document_processor = DocumentProcessor()
