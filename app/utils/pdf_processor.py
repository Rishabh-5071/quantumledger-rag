# app/utils/pdf_processor.py
# PDF text extraction utility

from PyPDF2 import PdfReader
import os

class PDFProcessor:
    """Handle PDF file processing"""
    
    def __init__(self):
        """Initialize PDF processor"""
        print("✓ PDF Processor initialized")
    
    def extract_text(self, pdf_path: str) -> str:
        """
        Extract all text from PDF
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Extracted text as string
        """
        try:
            reader = PdfReader(pdf_path)
            text = ""
            
            print(f"Processing PDF: {os.path.basename(pdf_path)}")
            print(f"Total pages: {len(reader.pages)}")
            
            for i, page in enumerate(reader.pages, 1):
                page_text = page.extract_text()
                text += page_text + "\n\n"
                print(f"  Extracted page {i}/{len(reader.pages)}")
            
            return text.strip()
        
        except Exception as e:
            print(f"PDF extraction error: {str(e)}")
            raise Exception(f"Failed to extract PDF: {str(e)}")
    
    def get_metadata(self, pdf_path: str) -> dict:
        """
        Extract PDF metadata
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dictionary with metadata
        """
        try:
            reader = PdfReader(pdf_path)
            metadata = reader.metadata
            
            return {
                "title": metadata.get("/Title", ""),
                "author": metadata.get("/Author", ""),
                "subject": metadata.get("/Subject", ""),
                "creator": metadata.get("/Creator", ""),
                "pages": len(reader.pages)
            }
        
        except Exception as e:
            print(f"Metadata extraction error: {str(e)}")
            return {"pages": 0}
    
    def extract_with_metadata(self, pdf_path: str) -> tuple[str, dict]:
        """
        Extract both text and metadata
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Tuple of (text, metadata)
        """
        text = self.extract_text(pdf_path)
        metadata = self.get_metadata(pdf_path)
        return text, metadata

# Singleton instance
pdf_processor = PDFProcessor()
