# app/routes/search_routes.py
# API routes for semantic search - WITH AUTHENTICATION


from flask import Blueprint, request, jsonify
from app.utils.embedding_service import embedding_service
from app.utils.vector_db import vector_db
from app.utils.error_handler import error_handler

# ← ADD THESE IMPORTS
from auth import require_auth, get_current_user_id


# Create Blueprint
search_bp = Blueprint('search', __name__, url_prefix='/api/search')



@search_bp.route('', methods=['POST'], strict_slashes=False)
@require_auth  # ← ADD THIS DECORATOR
def search():
    """
    Perform semantic search across uploaded documents
    **NOW REQUIRES AUTHENTICATION** - Only searches user's own documents
    
    Expected JSON: {"query": "search text", "limit": 10, "threshold": 0.5}
    Returns: JSON with search results
    """
    # ← ADD THIS: Get authenticated user ID
    user_id = get_current_user_id()
    
    try:
        # Get request data
        data = request.get_json()
        
        if not data or 'query' not in data:
            return jsonify({
                'success': False,
                'error': 'Query text is required'
            }), 400
        
        query_text = data['query']
        limit = data.get('limit', 10)
        threshold = data.get('threshold', 0.5)
        
        # Validate parameters
        if not query_text.strip():
            return jsonify({
                'success': False,
                'error': 'Query cannot be empty'
            }), 400
        
        print(f"\n🔍 Search query: {query_text} (User: {user_id})")
        print(f"Limit: {limit}, Threshold: {threshold}")
        
        # Generate embedding for query
        query_embedding = embedding_service.generate_embedding(query_text)
        
        # ← MODIFIED: Search in vector database with user_id filter
        results = vector_db.search_similar(
            query_embedding=query_embedding,
            limit=limit,
            threshold=threshold,
            user_id=user_id  # ← ADD THIS PARAMETER
        )
        
        print(f"✓ Found {len(results)} results for user {user_id}\n")
        
        # Format results
        formatted_results = []
        for result in results:
            formatted_results.append({
                'id': result['id'],
                'content': result['content'],
                'similarity': round(result['similarity'], 4),
                'metadata': result.get('metadata', {})
            })
        
        return jsonify({
            'success': True,
            'query': query_text,
            'results_count': len(formatted_results),
            'results': formatted_results,
            'user_id': user_id  # ← ADD THIS
        }), 200
        
    except Exception as e:
        print(f"Search error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        response, status = error_handler.format_error(e, "Search failed")
        return jsonify(response), status



@search_bp.route('/files', methods=['GET'])
@require_auth  # ← ADD THIS DECORATOR
def list_files():
    """
    List all uploaded files with their status
    **NOW REQUIRES AUTHENTICATION** - Only lists user's own files
    
    Returns: JSON with list of files
    """
    # ← ADD THIS: Get authenticated user ID
    user_id = get_current_user_id()
    
    try:
        print(f"\n📂 Listing uploaded files for user {user_id}...")
        
        # ← MODIFIED: Query files with user_id filter
        response = vector_db.client.table('uploaded_files')\
            .select('*')\
            .eq('user_id', user_id)\
            .order('upload_date', desc=True)\
            .execute()
        
        print(f"✓ Found {len(response.data)} files for user {user_id}\n")
        
        return jsonify({
            'success': True,
            'count': len(response.data),
            'files': response.data,
            'user_id': user_id  # ← ADD THIS
        }), 200
        
    except Exception as e:
        print(f"List files error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        response, status = error_handler.format_error(e, "Failed to list files")
        return jsonify(response), status
