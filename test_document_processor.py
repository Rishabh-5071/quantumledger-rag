# test_document_processor.py
# Test document processing functionality

import os
import sys
from app.utils.document_processor import document_processor

print("📄 Testing Document Processor...\n")

# Test 1: Create a test text file
print("1. Creating test text file...")
test_file = "test_sample.txt"
with open(test_file, 'w', encoding='utf-8') as f:
    f.write("""This is a test document for the Multimodal RAG System.
    
The system can process multiple types of documents including:
- PDF files
- DOCX files
- Images with text (OCR)

This text will be chunked and embedded for semantic search.""")

print(f"✓ Test file created: {test_file}\n")

# Test 2: Read and chunk the text
print("2. Testing text chunking...")
with open(test_file, 'r', encoding='utf-8') as f:
    text = f.read()

chunks = document_processor.chunk_text(text, chunk_size=100, overlap=20)
print(f"✓ Text split into {len(chunks)} chunks")
for i, chunk in enumerate(chunks, 1):
    print(f"   Chunk {i}: {len(chunk)} characters")
print()

# Test 3: Verify Tesseract is accessible
print("3. Testing Tesseract OCR availability...")
try:
    import pytesseract
    version = pytesseract.get_tesseract_version()
    print(f"✓ Tesseract is installed: Version {version}\n")
except Exception as e:
    print(f"⚠ Tesseract check: {str(e)}")
    print("   Note: Tesseract is required for image OCR\n")

# Clean up
os.remove(test_file)

print("=" * 50)
print("✓ Document Processor Module Ready!")
print("=" * 50)
