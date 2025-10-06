# app/routes/rag_routes.py
# RAG (Retrieval Augmented Generation) API endpoints - WITH AUTHENTICATION


from flask import Blueprint, request, jsonify
from app.utils.rag_pipeline import rag_pipeline
from app.utils.validators import input_validator
from app.utils.error_handler import error_handler

# ← ADD THESE IMPORTS
from auth import require_auth, get_current_user_id


# Create Blueprint
rag_bp = Blueprint("rag", __name__, url_prefix="/api/rag")



@rag_bp.route("/answer", methods=["POST"])
@require_auth  # ← ADD THIS DECORATOR
def answer_question():
    """
    Answer a question using RAG pipeline
    **NOW REQUIRES AUTHENTICATION** - Only searches user's own documents
    
    Expected JSON:
        {
            "query": "Your question here",
            "limit": 5,
            "threshold": 0.3
        }
    
    Returns:
        JSON with answer and sources
    """
    # ← ADD THIS: Get authenticated user ID
    user_id = get_current_user_id()
    
    try:
        # Get request data
        data = request.get_json(force=True)
        
        query = data.get("query", "").strip()
        limit = data.get("limit", 5)
        threshold = data.get("threshold", 0.3)
        
        # Validate query
        is_valid, error_msg = input_validator.validate_query(query)
        if not is_valid:
            return jsonify({
                "success": False,
                "error": error_msg
            }), 400
        
        # Validate threshold
        is_valid, error_msg = input_validator.validate_threshold(threshold)
        if not is_valid:
            return jsonify({
                "success": False,
                "error": error_msg
            }), 400
        
        print(f"\n🔍 RAG Query: {query} (User: {user_id})")
        print(f"Limit: {limit}, Threshold: {threshold}")
        
        # ← MODIFIED: Process query through RAG pipeline with user_id
        result = rag_pipeline.answer_query(
            query=query,
            limit=limit,
            threshold=threshold,
            user_id=user_id  # ← ADD THIS PARAMETER
        )
        
        if not result["success"]:
            return jsonify({
                "success": False,
                "error": result.get("error", "Failed to generate answer")
            }), 500
        
        print(f"✓ Answer generated for user {user_id} ({result.get('tokens_used', 0)} tokens)\n")
        
        return jsonify({
            "success": True,
            "query": query,
            "answer": result["answer"],
            "sources": result["sources"],
            "context_count": result["context_count"],
            "model": result.get("model", "unknown"),
            "tokens_used": result.get("tokens_used", 0),
            "user_id": user_id  # ← ADD THIS
        }), 200
        
    except Exception as e:
        print(f"RAG error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        response, status = error_handler.format_error(e, "Failed to generate answer")
        return jsonify(response), status
