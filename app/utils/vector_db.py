# app/utils/vector_db.py
# Handles vector database operations with Supabase - WITH USER AUTHENTICATION


import os
import json
import numpy as np
from typing import List, Dict, Optional
from datetime import datetime
from supabase import create_client, Client
from dotenv import load_dotenv


# Load environment variables
load_dotenv()


class VectorDatabase:
    """Manages vector storage and retrieval using Supabase pgvector"""
    
    def __init__(self):
        """Initialize Supabase client"""
        url = os.getenv('SUPABASE_URL')
        key = os.getenv('SUPABASE_KEY')
        
        if not url or not key:
            raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in .env")
        
        self.client: Client = create_client(url, key)
        print("✓ Connected to Supabase vector database")
    
    def store_embedding(self, content: str, embedding: List[float],
                       metadata: Optional[Dict] = None, 
                       user_id: Optional[str] = None) -> Dict:  # ← ADD user_id
        """
        Store a single document embedding
        
        Args:
            content: The text content
            embedding: The embedding vector
            metadata: Additional metadata (optional)
            user_id: User ID for multi-user support (optional)
            
        Returns:
            Dictionary with insertion result
        """
        try:
            # Prepare data
            data = {
                'content': content,
                'embedding': embedding,
                'metadata': metadata or {},
                'created_at': datetime.utcnow().isoformat()
            }
            
            # ← ADD: Include user_id if provided
            if user_id:
                data['user_id'] = user_id
            
            # Insert into database
            response = self.client.table('document_embeddings').insert(data).execute()
            
            return {
                'success': True,
                'id': response.data[0]['id'],
                'message': 'Embedding stored successfully'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def store_embeddings_batch(self, items: List[Dict]) -> Dict:
        """
        Store multiple embeddings in a batch
        **NOW SUPPORTS USER_ID** - Each item should include 'user_id'
        
        Args:
            items: List of dictionaries containing content, embedding, metadata, and user_id
            
        Returns:
            Dictionary with batch insertion result
        """
        try:
            # Prepare batch data
            batch_data = []
            for item in items:
                data_row = {
                    'content': item['content'],
                    'embedding': item['embedding'],
                    'metadata': item.get('metadata', {}),
                    'created_at': datetime.utcnow().isoformat()
                }
                
                # ← ADD: Include user_id if present
                if 'user_id' in item:
                    data_row['user_id'] = item['user_id']
                
                batch_data.append(data_row)
            
            # Insert batch
            response = self.client.table('document_embeddings').insert(batch_data).execute()
            
            return {
                'success': True,
                'count': len(response.data),
                'message': f'Stored {len(response.data)} embeddings'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def search_similar(self, query_embedding: List[float],
                      limit: int = 10,
                      threshold: float = 0.5,
                      user_id: Optional[str] = None) -> List[Dict]:  # ← ADD user_id
        """
        Search for similar documents using vector similarity
        **NOW SUPPORTS USER FILTERING** - Only returns user's own documents
        
        Args:
            query_embedding: The query embedding vector
            limit: Maximum number of results to return
            threshold: Minimum similarity threshold (0-1)
            user_id: Filter by user ID (required for multi-user)
            
        Returns:
            List of matching documents with similarity scores
        """
        try:
            # Ensure embedding is a list of floats
            if not isinstance(query_embedding, list):
                query_embedding = query_embedding.tolist()
            
            # Debug logging
            print(f"Searching with threshold: {threshold}, limit: {limit}, user_id: {user_id}")
            print(f"Query embedding length: {len(query_embedding)}")
            
            # ← MODIFIED: Get documents from database with user filter
            print("Fetching documents from database...")
            query = self.client.table('document_embeddings').select('id, content, metadata, embedding')
            
            # ← ADD: Filter by user_id if provided
            if user_id:
                query = query.eq('user_id', user_id)
                print(f"Filtering by user_id: {user_id}")
            
            all_docs_response = query.execute()
            
            if not all_docs_response or not all_docs_response.data:
                print(f"No documents found in database for user {user_id}")
                return []
            
            print(f"Retrieved {len(all_docs_response.data)} documents for user {user_id}")
            
            # Calculate similarity in Python
            results = []
            query_vec = np.array(query_embedding, dtype=np.float64)
            
            for idx, doc in enumerate(all_docs_response.data):
                try:
                    # Get embedding - handle different formats
                    doc_emb = doc.get('embedding', [])
                    
                    # Convert to numpy array with explicit float type
                    if isinstance(doc_emb, str):
                        # If it's a string, parse it
                        doc_emb = json.loads(doc_emb)
                    
                    # Ensure it's a list
                    if not isinstance(doc_emb, list):
                        print(f"Document {doc['id']}: Invalid embedding type {type(doc_emb)}")
                        continue
                    
                    # Convert to float array - EXPLICIT conversion
                    doc_embedding = np.array([float(x) for x in doc_emb], dtype=np.float64)
                    
                    # Verify dimensions match
                    if len(doc_embedding) != len(query_vec):
                        print(f"Document {doc['id']}: Dimension mismatch {len(doc_embedding)} vs {len(query_vec)}")
                        continue
                    
                    # Calculate cosine similarity manually (no numpy vector operations)
                    dot_product = np.sum(query_vec * doc_embedding)
                    norm_query = np.sqrt(np.sum(query_vec ** 2))
                    norm_doc = np.sqrt(np.sum(doc_embedding ** 2))
                    
                    if norm_query == 0 or norm_doc == 0:
                        similarity = 0.0
                    else:
                        similarity = dot_product / (norm_query * norm_doc)
                    
                    print(f"Document {doc['id']}: similarity = {similarity:.4f}")
                    
                    # Filter by threshold
                    if similarity > threshold:
                        results.append({
                            'id': doc['id'],
                            'content': doc['content'],
                            'metadata': doc['metadata'],
                            'similarity': float(similarity)
                        })
                except Exception as e:
                    print(f"Error processing document {doc.get('id', idx)}: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    continue
            
            # Sort by similarity (descending)
            results.sort(key=lambda x: x['similarity'], reverse=True)
            
            print(f"Found {len(results)} results with similarity > {threshold}")
            
            # Return top results
            return results[:limit]
        
        except Exception as e:
            print(f"Search error: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    def store_file_metadata(self, filename: str, file_type: str,
                           file_size: int, 
                           user_id: Optional[str] = None,  # ← ADD user_id
                           metadata: Optional[Dict] = None) -> Dict:
        """
        Store metadata about an uploaded file
        **NOW SUPPORTS USER ASSOCIATION**
        
        Args:
            filename: Name of the uploaded file
            file_type: Type/extension of the file
            file_size: Size in bytes
            user_id: User ID who uploaded the file
            metadata: Additional metadata
            
        Returns:
            Dictionary with insertion result
        """
        try:
            data = {
                'filename': filename,
                'file_type': file_type,
                'file_size': file_size,
                'upload_date': datetime.utcnow().isoformat(),
                'processing_status': 'pending',
                'metadata': metadata or {}
            }
            
            # ← ADD: Include user_id if provided
            if user_id:
                data['user_id'] = user_id
            
            response = self.client.table('uploaded_files').insert(data).execute()
            
            return {
                'success': True,
                'file_id': response.data[0]['id'],
                'message': 'File metadata stored'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def update_file_status(self, file_id: int, status: str) -> Dict:
        """
        Update the processing status of a file
        
        Args:
            file_id: ID of the file record
            status: New status (pending/processing/completed/failed)
            
        Returns:
            Dictionary with update result
        """
        try:
            response = self.client.table('uploaded_files').update({
                'processing_status': status
            }).eq('id', file_id).execute()
            
            return {
                'success': True,
                'message': f'Status updated to {status}'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def store_audio_transcripts(self, file_id: int, segments: List[Dict]) -> int:
        """
        Store audio transcript segments with timestamps
        
        Args:
            file_id: ID of the uploaded audio file
            segments: List of segment dicts with start, end, text
            
        Returns:
            Number of segments stored
        """
        try:
            rows = []
            for s in segments:
                if not s.get('text', '').strip():
                    continue
                rows.append({
                    "file_id": file_id,
                    "start_sec": s["start"],
                    "end_sec": s["end"],
                    "text": s["text"],
                    "metadata": {}
                })
            
            if not rows:
                return 0
                
            response = self.client.table("audio_transcripts").insert(rows).execute()
            return len(response.data)
        except Exception as e:
            print(f"Error storing transcripts: {str(e)}")
            return 0


    def store_clap_embeddings(self, file_id: int, spans: List[Dict], embeddings: List[List[float]]) -> int:
        """
        Store CLAP audio embeddings
        
        Args:
            file_id: ID of the uploaded audio file
            spans: List of time spans with start, end
            embeddings: List of 512-dim CLAP embeddings
            
        Returns:
            Number of embeddings stored
        """
        try:
            rows = []
            for span, emb in zip(spans, embeddings):
                rows.append({
                    "file_id": file_id,
                    "start_sec": span["start"],
                    "end_sec": span["end"],
                    "embedding": emb,
                    "metadata": span.get("metadata", {})
                })
            
            if not rows:
                return 0
                
            response = self.client.table("audio_embeddings_clap").insert(rows).execute()
            return len(response.data)
        except Exception as e:
            print(f"Error storing CLAP embeddings: {str(e)}")
            return 0


    def search_clap_text_to_audio(self, query_emb: List[float], limit: int = 10, threshold: float = 0.25):
        """
        Search audio by text query using CLAP embeddings
        
        Args:
            query_emb: 512-dim CLAP text embedding
            limit: Max results to return
            threshold: Minimum similarity score
            
        Returns:
            List of matching audio segments with timestamps
        """
        try:
            # Fetch all CLAP embeddings and compute similarity locally
            all_rows = self.client.table("audio_embeddings_clap").select(
                "id,file_id,start_sec,end_sec,metadata,embedding"
            ).execute().data
            
            if not all_rows:
                print("No CLAP embeddings found in database")
                return []
            
            q = np.array(query_emb, dtype=np.float64)
            results = []
            
            for r in all_rows:
                try:
                    emb = r.get("embedding", [])
                    if not emb:
                        continue
                    
                    # Handle different embedding formats
                    if isinstance(emb, str):
                        emb = json.loads(emb)
                    
                    v = np.array([float(x) for x in emb], dtype=np.float64)
                    
                    # Verify dimensions
                    if len(v) != len(q):
                        print(f"Dimension mismatch: {len(v)} vs {len(q)}")
                        continue
                    
                    # Cosine similarity
                    dot_product = np.sum(q * v)
                    norm_q = np.sqrt(np.sum(q ** 2))
                    norm_v = np.sqrt(np.sum(v ** 2))
                    
                    if norm_q == 0 or norm_v == 0:
                        similarity = 0.0
                    else:
                        similarity = dot_product / (norm_q * norm_v)
                    
                    if similarity > threshold:
                        results.append({
                            "id": r["id"],
                            "file_id": r["file_id"],
                            "start_sec": r["start_sec"],
                            "end_sec": r["end_sec"],
                            "metadata": r.get("metadata", {}),
                            "similarity": float(similarity)
                        })
                except Exception as e:
                    print(f"Error processing CLAP embedding {r.get('id')}: {str(e)}")
                    continue
            
            # Sort by similarity descending
            results.sort(key=lambda x: x["similarity"], reverse=True)
            
            print(f"Found {len(results)} audio matches with similarity > {threshold}")
            
            return results[:limit]
            
        except Exception as e:
            print(f"CLAP search error: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    def get_all_documents(self, limit: int = 100, user_id: Optional[str] = None) -> List[Dict]:  # ← ADD user_id
        """
        Retrieve all stored documents
        **NOW SUPPORTS USER FILTERING**
        
        Args:
            limit: Maximum number of documents to return
            user_id: Filter by user ID (optional)
            
        Returns:
            List of documents
        """
        try:
            query = self.client.table('document_embeddings').select('*').limit(limit)
            
            # ← ADD: Filter by user if provided
            if user_id:
                query = query.eq('user_id', user_id)
            
            response = query.execute()
            return response.data
        except Exception as e:
            print(f"Retrieval error: {str(e)}")
            return []
    
    def get_all_files(self, limit: int = 100, user_id: Optional[str] = None) -> List[Dict]:  # ← ADD user_id
        """
        Retrieve all uploaded files metadata
        **NOW SUPPORTS USER FILTERING**
        
        Args:
            limit: Maximum number of files to return
            user_id: Filter by user ID (optional)
            
        Returns:
            List of file metadata
        """
        try:
            query = self.client.table('uploaded_files').select('*').order('upload_date', desc=True).limit(limit)
            
            # ← ADD: Filter by user if provided
            if user_id:
                query = query.eq('user_id', user_id)
            
            response = query.execute()
            return response.data
        except Exception as e:
            print(f"Retrieval error: {str(e)}")
            return []
            
    def store_clip_image_embeddings(self, file_id: int, embeddings: List[List[float]], metadata: Dict = None) -> int:
        """
        Store CLIP image embeddings (512-dim)
        
        Args:
            file_id: ID of the uploaded image
            embeddings: List of 512-dim CLIP embeddings
            metadata: Additional metadata
            
        Returns:
            Number of embeddings stored
        """
        try:
            rows = []
            for emb in embeddings:
                rows.append({
                    "file_id": file_id,
                    "embedding": emb,
                    "metadata": metadata or {}
                })
            
            if not rows:
                return 0
                
            response = self.client.table("image_embeddings_clip").insert(rows).execute()
            return len(response.data)
        except Exception as e:
            print(f"Error storing CLIP embeddings: {str(e)}")
            return 0


    def store_ocr_text(self, file_id: int, ocr_results: List[Dict]) -> int:
        """
        Store OCR extracted text with bounding boxes
        
        Args:
            file_id: ID of the uploaded image
            ocr_results: List of dicts with text, bbox, confidence
            
        Returns:
            Number of text entries stored
        """
        try:
            rows = []
            for result in ocr_results:
                rows.append({
                    "file_id": file_id,
                    "text": result["text"],
                    "bbox": result.get("bbox", {}),
                    "confidence": result.get("confidence", 0.0),
                    "metadata": {}
                })
            
            if not rows:
                return 0
                
            response = self.client.table("image_ocr_text").insert(rows).execute()
            return len(response.data)
        except Exception as e:
            print(f"Error storing OCR text: {str(e)}")
            return 0


    def search_clip_text_to_image(self, query_emb: List[float], limit: int = 10, threshold: float = 0.25):
        """
        Search images by text query using CLIP embeddings
        
        Args:
            query_emb: 512-dim CLIP text embedding
            limit: Max results to return
            threshold: Minimum similarity score
            
        Returns:
            List of matching images with similarity scores
        """
        try:
            # Fetch all CLIP image embeddings
            all_rows = self.client.table("image_embeddings_clip").select(
                "id,file_id,metadata,embedding"
            ).execute().data
            
            if not all_rows:
                print("No CLIP image embeddings found in database")
                return []
            
            import numpy as np
            q = np.array(query_emb, dtype=np.float64)
            results = []
            
            for r in all_rows:
                try:
                    emb = r.get("embedding", [])
                    if not emb:
                        continue
                    
                    if isinstance(emb, str):
                        emb = json.loads(emb)
                    
                    v = np.array([float(x) for x in emb], dtype=np.float64)
                    
                    if len(v) != len(q):
                        continue
                    
                    # Cosine similarity
                    dot_product = np.sum(q * v)
                    norm_q = np.sqrt(np.sum(q ** 2))
                    norm_v = np.sqrt(np.sum(v ** 2))
                    
                    if norm_q == 0 or norm_v == 0:
                        similarity = 0.0
                    else:
                        similarity = dot_product / (norm_q * norm_v)
                    
                    if similarity > threshold:
                        results.append({
                            "id": r["id"],
                            "file_id": r["file_id"],
                            "metadata": r.get("metadata", {}),
                            "similarity": float(similarity)
                        })
                except Exception as e:
                    print(f"Error processing CLIP embedding {r.get('id')}: {str(e)}")
                    continue
            
            # Sort by similarity descending
            results.sort(key=lambda x: x["similarity"], reverse=True)
            
            print(f"Found {len(results)} image matches with similarity > {threshold}")
            
            return results[:limit]
            
        except Exception as e:
            print(f"CLIP search error: {str(e)}")
            import traceback
            traceback.print_exc()
            return []


    def search_clip_image_to_image(self, query_emb: List[float], limit: int = 10, threshold: float = 0.3):
        """
        Search similar images using CLIP embeddings (same as text_to_image)
        
        Args:
            query_emb: 512-dim CLIP image embedding
            limit: Max results to return
            threshold: Minimum similarity score
            
        Returns:
            List of matching images
        """
        return self.search_clip_text_to_image(query_emb, limit, threshold)




# Singleton instance
vector_db = VectorDatabase()
