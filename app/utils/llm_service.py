# app/utils/llm_service.py
# LLM service for answer generation using Groq API

import os
from groq import Groq
from typing import List, Dict

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.1-8b-instant")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.1"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1024"))

class LLMService:
    """Handles LLM-based answer generation with Groq"""
    
    def __init__(self):
        """Initialize Groq client"""
        if not GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY not found in environment variables")
        
        self.client = Groq(api_key=GROQ_API_KEY)
        self.model = LLM_MODEL
        print(f"✓ LLM Service initialized (Model: {self.model})")

    def generate_answer(self, query: str, context_items: List[Dict], system_prompt: str = None) -> Dict:
        """
        Generate answer based on query and retrieved context
        
        Args:
            query: User's question
            context_items: List of retrieved context with metadata
            system_prompt: Optional custom system prompt
            
        Returns:
            Dict with answer, sources, and metadata
        """
        try:
            # Build context string with citations
            context_str = self._build_context_string(context_items)
            
            # Default system prompt
            if not system_prompt:
                system_prompt = """You are a helpful AI assistant for a multimodal RAG system.

Your task is to answer user questions based ONLY on the provided context.

IMPORTANT RULES:
1. Use ONLY information from the provided context
2. Include inline citations like [Source 1] or [Source 2] after each claim
3. If the context doesn't contain enough information, say "I don't have enough information to answer this question."
4. Be concise and accurate
5. Cite multiple sources if they support the same point

Context format:
- [Source N] represents different documents/audio/images
- Always cite the source number when using information"""

            # Build messages
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Context:\n{context_str}\n\nQuestion: {query}\n\nPlease provide a detailed answer with inline citations."}
            ]
            
            # Call Groq API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=LLM_TEMPERATURE,
                max_tokens=LLM_MAX_TOKENS
            )
            
            answer = response.choices[0].message.content
            sources = self._extract_sources(context_items)
            
            return {
                "answer": answer,
                "sources": sources,
                "model": response.model,
                "tokens_used": response.usage.total_tokens,
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens
            }
        
        except Exception as e:
            print(f"Error generating answer: {str(e)}")
            return {
                "answer": f"Error generating answer: {str(e)}",
                "sources": [],
                "model": self.model,
                "tokens_used": 0
            }

    def _build_context_string(self, context_items: List[Dict]) -> str:
        """Build formatted context string with source numbers"""
        context_parts = []
        
        for idx, item in enumerate(context_items, 1):
            content = item.get("content", "")
            metadata = item.get("metadata", {})
            modality = metadata.get("modality", "unknown")
            
            # Format based on modality
            if modality == "text":
                filename = metadata.get("filename", "Unknown")
                context_parts.append(f"[Source {idx}] (Document: {filename})\n{content}\n")
            
            elif modality == "audio":
                filename = metadata.get("filename", "Unknown")
                start_time = metadata.get("start_time", "0:00")
                end_time = metadata.get("end_time", "0:00")
                context_parts.append(f"[Source {idx}] (Audio: {filename}, {start_time}-{end_time})\n{content}\n")
            
            elif modality == "image" or modality == "image_ocr":
                filename = metadata.get("filename", "Unknown")
                context_parts.append(f"[Source {idx}] (Image: {filename})\n{content}\n")
            
            else:
                context_parts.append(f"[Source {idx}]\n{content}\n")
        
        return "\n".join(context_parts)

    def _extract_sources(self, context_items: List[Dict]) -> List[Dict]:
        """Extract source metadata for response"""
        sources = []
        
        for idx, item in enumerate(context_items, 1):
            metadata = item.get("metadata", {})
            sources.append({
                "source_number": idx,
                "modality": metadata.get("modality", "unknown"),
                "filename": metadata.get("filename", "Unknown"),
                "similarity": item.get("similarity", 0.0)
            })
        
        return sources

# Singleton instance
llm_service = LLMService()
