# app/utils/image_processor.py
# Image preprocessing and OCR extraction

import os
from PIL import Image
from typing import Dict, List

OCR_LANG = os.getenv("OCR_LANGUAGE", "en")
USE_GPU = os.getenv("PADDLEOCR_USE_GPU", "False").lower() == "true"

class ImageProcessor:
    """Handles image preprocessing and OCR"""
    
    def __init__(self):
        """Initialize PaddleOCR"""
        try:
            print(f"Loading PaddleOCR (language: {OCR_LANG}, GPU: {USE_GPU})...")
            from paddleocr import PaddleOCR
            # FIX: Use 'use_textline_orientation' instead of deprecated 'use_angle_cls'
            self.ocr = PaddleOCR(use_textline_orientation=True, lang=OCR_LANG)
            self.ocr_available = True
            print("✓ PaddleOCR loaded")
        except Exception as e:
            print(f"⚠ PaddleOCR not available: {str(e)}")
            self.ocr = None
            self.ocr_available = False

    def extract_text(self, image_path: str) -> Dict:
        """
        Extract text from image with bounding boxes
        
        Args:
            image_path: Path to image file
            
        Returns:
            Dict with text, boxes, confidence scores
        """
        if not self.ocr_available:
            return {
                "text": [],
                "boxes": [],
                "full_text": ""
            }
        
        try:
            # Run OCR
            result = self.ocr.ocr(image_path)
            
            if not result or not isinstance(result, list) or not result[0]:
                return {
                    "text": [],
                    "boxes": [],
                    "full_text": ""
                }
            
            # Check if result format is valid
            if not isinstance(result[0], list):
                print(f"⚠ Unexpected OCR result format: {type(result[0])}")
                return {
                    "text": [],
                    "boxes": [],
                    "full_text": ""
                }
            
            texts = []
            boxes = []
            
            for line in result[0]:
                if not isinstance(line, (list, tuple)) or len(line) < 2:
                    continue
                
                box_coords = line[0]
                text_info = line[1]
                
                # Handle different formats
                if isinstance(text_info, (list, tuple)) and len(text_info) >= 2:
                    text = str(text_info[0])
                    confidence = float(text_info[1])
                elif isinstance(text_info, dict):
                    text = text_info.get('text', text_info.get('transcription', ''))
                    confidence = float(text_info.get('score', text_info.get('confidence', 0.0)))
                elif isinstance(text_info, str):
                    text = text_info
                    confidence = 1.0
                else:
                    continue
                
                # Convert box to simple format
                if isinstance(box_coords, (list, tuple)) and len(box_coords) >= 4:
                    x_coords = [pt[0] for pt in box_coords]
                    y_coords = [pt[1] for pt in box_coords]
                    
                    bbox = {
                        "x": int(min(x_coords)),
                        "y": int(min(y_coords)),
                        "width": int(max(x_coords) - min(x_coords)),
                        "height": int(max(y_coords) - min(y_coords))
                    }
                    
                    texts.append({
                        "text": text,
                        "bbox": bbox,
                        "confidence": confidence
                    })
                    boxes.append(bbox)
            
            full_text = " ".join([t["text"] for t in texts])
            
            return {
                "text": texts,
                "boxes": boxes,
                "full_text": full_text
            }
        
        except Exception as e:
            print(f"⚠ OCR error (skipping): {str(e)}")
            return {
                "text": [],
                "boxes": [],
                "full_text": ""
            }

    def get_image_info(self, image_path: str) -> Dict:
        """Get image dimensions and format"""
        try:
            with Image.open(image_path) as img:
                return {
                    "width": img.width,
                    "height": img.height,
                    "format": img.format.lower() if img.format else "unknown"
                }
        except Exception as e:
            print(f"Image info error: {str(e)}")
            return {"width": 0, "height": 0, "format": "unknown"}

# Singleton instance
image_processor = ImageProcessor()
