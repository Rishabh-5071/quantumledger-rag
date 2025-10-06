# app/utils/rag_pipeline.py
# RAG pipeline for cross-modal retrieval and answer generation - WITH USER FILTERING


from typing import Dict, List, Optional
from app.utils.vector_db import vector_db
from app.utils.embedding_service import embedding_service
from app.utils.llm_service import llm_service



class RAGPipeline:
    """Handles end-to-end RAG pipeline: retrieve + generate"""
    
    def __init__(self):
        """Initialize RAG pipeline"""
        self.vector_db = vector_db
        self.embedding_service = embedding_service
        self.llm_service = llm_service
        print("✓ RAG Pipeline initialized")


    def format_sources_with_snippets(self, context_items: List[Dict]) -> List[Dict]:
        """
        Format sources with text snippets
        
        Args:
            context_items: List of retrieved context items
            
        Returns:
            List of formatted source dictionaries with snippets
        """
        sources = []
        for i, item in enumerate(context_items, 1):
            # Get snippet (first 200 chars)
            content = item.get("content", "")
            snippet = content[:200] + "..." if len(content) > 200 else content
            
            sources.append({
                "source_number": i,
                "filename": item["metadata"].get("filename", "unknown"),
                "similarity": round(item["similarity"], 3),
                "snippet": snippet
            })
        return sources


    def answer_query(
        self, 
        query: str, 
        limit: int = 5, 
        threshold: float = 0.3,
        user_id: Optional[str] = None
    ) -> Dict:
        """
        Answer a query using the RAG pipeline
        
        Args:
            query: The user's question
            limit: Max number of context items to retrieve
            threshold: Minimum similarity score for context
            user_id: The ID of the user making the request
            
        Returns:
            Dictionary with the answer and sources
        """
        try:
            # Step 1: Generate query embedding
            query_embedding = self.embedding_service.generate_embeddings([query])[0]
            
            # Step 2: Retrieve relevant context with user filtering
            text_results = self.vector_db.search_similar(
                query_embedding, 
                limit=limit, 
                threshold=threshold,
                user_id=user_id
            )
            
            # FIX: Handle the case where no relevant documents are found
            if not text_results:
                return {
                    "success": True, # <-- ADD THIS KEY
                    "answer": "I'm sorry, but I couldn't find any relevant information in your documents to answer that question. Please try rephrasing it or upload more documents.",
                    "sources": [],
                    "context_count": 0
                }

            # Format context items
            context_items = []
            for item in text_results:
                context_items.append({
                    "content": item.get("content", ""),
                    "metadata": item.get("metadata", {}),
                    "similarity": item.get("similarity", 0.0)
                })
            
            # Check if we have enough context
            if not context_items:
                return {
                    "success": False,
                    "answer": "I couldn't find any relevant information in your documents to answer your question.",  # ← Updated message
                    "sources": [],
                    "context_count": 0
                }
            
            # Step 3: Generate answer using LLM
            llm_response = self.llm_service.generate_answer(query, context_items)
            
            # Step 4: Format sources with snippets
            sources_with_snippets = self.format_sources_with_snippets(context_items)
            
            return {
                "success": True,
                "query": query,
                "answer": llm_response["answer"],
                "sources": sources_with_snippets,
                "context_count": len(context_items),
                "model": llm_response["model"],
                "tokens_used": llm_response["tokens_used"]
            }
        
        except Exception as e:
            print(f"RAG pipeline error: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "answer": f"Error processing query: {str(e)}",
                "sources": [],
                "context_count": 0
            }



# Singleton instance
rag_pipeline = RAGPipeline()
