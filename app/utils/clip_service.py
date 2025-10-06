# app/utils/clip_service.py
# CLIP embeddings for image<->text retrieval

import os
import torch
from PIL import Image
from typing import List, Union
from transformers import CLIPProcessor, CLIPModel

CLIP_MODEL = os.getenv("CLIP_MODEL", "openai/clip-vit-base-patch32")

class ClipService:
    """Handles CLIP embeddings for images and text"""
    
    def __init__(self):
        """Load CLIP model once at startup"""
        print(f"Loading CLIP model: {CLIP_MODEL}...")
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.processor = CLIPProcessor.from_pretrained(CLIP_MODEL)
        self.model = CLIPModel.from_pretrained(CLIP_MODEL).to(self.device)
        print(f"✓ CLIP model loaded on {self.device}")

    def encode_images(self, image_paths: List[str]) -> List[List[float]]:
        """
        Encode images to CLIP embeddings
        
        Args:
            image_paths: List of paths to image files
            
        Returns:
            List of 512-dim embeddings
        """
        try:
            images = [Image.open(path).convert("RGB") for path in image_paths]
            
            inputs = self.processor(
                images=images,
                return_tensors="pt",
                padding=True
            ).to(self.device)
            
            with torch.no_grad():
                image_features = self.model.get_image_features(**inputs)
            
            # L2 normalize for cosine similarity
            image_features = torch.nn.functional.normalize(image_features, dim=-1)
            
            return image_features.cpu().tolist()
        
        except Exception as e:
            print(f"Error encoding images: {str(e)}")
            return []

    def encode_text(self, texts: List[str]) -> List[List[float]]:
        """
        Encode text queries to CLIP embeddings
        
        Args:
            texts: List of text strings
            
        Returns:
            List of 512-dim embeddings
        """
        try:
            inputs = self.processor(
                text=texts,
                return_tensors="pt",
                padding=True,
                truncation=True
            ).to(self.device)
            
            with torch.no_grad():
                text_features = self.model.get_text_features(**inputs)
            
            # L2 normalize
            text_features = torch.nn.functional.normalize(text_features, dim=-1)
            
            return text_features.cpu().tolist()
        
        except Exception as e:
            print(f"Error encoding text: {str(e)}")
            return []

# Singleton instance
clip_service = ClipService()
