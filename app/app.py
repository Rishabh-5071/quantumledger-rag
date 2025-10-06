# app/app.py
# Main Flask application entry point

import os
import logging
from datetime import datetime
from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv
from auth import require_auth, get_current_user_id


# Load environment variables
load_dotenv()

# Import models to ensure they're initialized
from app.utils.models import models
from app.utils.vector_db import vector_db

# Import all blueprints
from app.routes.upload_routes import upload_bp
from app.routes.search_routes import search_bp
from app.routes.audio_routes import audio_bp
from app.routes.image_routes import image_bp
from app.routes.rag_routes import rag_bp

# Create Flask app
app = Flask(__name__)

# Enhanced CORS Configuration
CORS(app, resources={
    r"/api/*": {
        "origins": ["http://localhost:3000", "http://localhost:5173", "http://localhost:5000", "*"],
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"],
        "expose_headers": ["Content-Type", "Authorization"],
        "supports_credentials": True,
        "max_age": 3600
    }
})

# Configure upload folder
UPLOAD_FOLDER = os.path.join(os.getcwd(), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100MB max

# Setup Logging System
LOG_FOLDER = os.path.join(os.getcwd(), "logs")
os.makedirs(LOG_FOLDER, exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(LOG_FOLDER, f'app_{datetime.now().strftime("%Y%m%d")}.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Request logging middleware
@app.before_request
def log_request_info():
    """Log all incoming requests"""
    logger.info(f"Request: {request.method} {request.path} - IP: {request.remote_addr}")
    if request.method == "POST" and request.is_json:
        # Log query data (but not sensitive info)
        data = request.get_json()
        if 'query' in data:
            logger.info(f"Query: {data['query'][:100]}...")  # First 100 chars

@app.after_request
def log_response_info(response):
    """Log all responses"""
    logger.info(f"Response: {response.status_code} - {request.path}")
    return response

# Register all blueprints
app.register_blueprint(upload_bp)
app.register_blueprint(search_bp)
app.register_blueprint(audio_bp)
app.register_blueprint(image_bp)
app.register_blueprint(rag_bp)


@app.route("/", methods=["GET"])
def home():
    """Root endpoint with API information"""
    return jsonify({
        "status": "healthy",
        "service": "Multimodal RAG System",
        "version": "1.0.0",
        "description": "Smart Innovation Hackathon Project",
        "team": "NTRO",
        "features": [
            "Text Document RAG (PDF, DOCX)",
            "Image Processing (OCR, CLIP)",
            "Audio Transcription (Whisper)",
            "Semantic Search",
            "Question Answering"
        ],
        "endpoints": {
            "upload": "/api/upload",
            "search": "/api/search",
            "audio": "/api/audio/*",
            "image": "/api/image/*",
            "rag": "/api/rag/*",
            "health": "/api/health",
            "stats": "/api/stats"
        },
        "documentation": "/api/docs"
    }), 200


@app.route("/api/health", methods=["GET"])
def health():
    """Detailed health check endpoint"""
    try:
        # Check model availability
        models_status = {
            "embedding_model": hasattr(models, 'embedding_model') and models.embedding_model is not None,
            "whisper_model": hasattr(models, 'audio_processor') and models.audio_processor is not None,
            "clip_model": hasattr(models, 'clip_service') and models.clip_service is not None,
            "clap_model": hasattr(models, 'clap_service') and models.clap_service is not None,
            "paddleocr": hasattr(models, 'image_processor') and models.image_processor.ocr_available,
            "llm_service": hasattr(models, 'llm_service') and models.llm_service is not None
        }
        
        # Check database connectivity
        db_status = vector_db is not None and hasattr(vector_db, 'client')
        
        # Determine overall health
        all_models_loaded = all(models_status.values())
        overall_status = "healthy" if (all_models_loaded and db_status) else "degraded"
        status_code = 200 if overall_status == "healthy" else 503
        
        return jsonify({
            "status": overall_status,
            "timestamp": datetime.now().isoformat(),
            "database": "connected" if db_status else "disconnected",
            "models": models_status,
            "llm_service": models.llm_service.model if hasattr(models, 'llm_service') else "unknown"
        }), status_code
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return jsonify({
            "status": "unhealthy",
            "error": str(e)
        }), 503


@app.route("/api/stats", methods=["GET"])
def stats():
    """Get system usage statistics"""
    try:
        # Get total files uploaded
        files_response = vector_db.client.table('uploaded_files').select('*').execute()
        all_files = files_response.data
        total_files = len(all_files)
        
        # Get files by status (column is 'processing_status' not 'status')
        completed = len([f for f in all_files if f.get('processing_status') == 'completed'])
        processing = len([f for f in all_files if f.get('processing_status') == 'processing'])
        failed = len([f for f in all_files if f.get('processing_status') == 'failed'])
        pending = len([f for f in all_files if f.get('processing_status') == 'pending'])
        
        # Get total embeddings (correct table name is 'document_embeddings')
        try:
            embeddings_response = vector_db.client.table('document_embeddings').select('id').execute()
            total_embeddings = len(embeddings_response.data)
        except:
            total_embeddings = 0
        
        return jsonify({
            "success": True,
            "stats": {
                "total_files": total_files,
                "files_by_status": {
                    "completed": completed,
                    "processing": processing,
                    "failed": failed,
                    "pending": pending
                },
                "total_embeddings": total_embeddings,
                "avg_chunks_per_file": round(total_embeddings / total_files, 2) if total_files > 0 else 0
            },
            "timestamp": datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Stats error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500



@app.route("/debug/routes", methods=["GET"])
def list_routes():
    """List all registered routes"""
    routes = []
    for rule in app.url_map.iter_rules():
        routes.append({
            "endpoint": rule.endpoint,
            "methods": sorted(list(rule.methods - {'HEAD', 'OPTIONS'})),
            "path": str(rule)
        })
    return jsonify({
        "success": True,
        "count": len(routes),
        "routes": sorted(routes, key=lambda x: x['path'])
    }), 200


@app.route("/api/docs", methods=["GET"])
def api_docs():
    """Simple API documentation"""
    docs = {
        "title": "Multimodal RAG System API",
        "version": "1.0.0",
        "description": "RESTful API for multimodal document processing and retrieval",
        "base_url": f"http://localhost:{os.getenv('PORT', 5000)}",
        "endpoints": [
            {
                "path": "/api/upload",
                "method": "POST",
                "description": "Upload and process a document (PDF, DOCX, TXT)",
                "body": "multipart/form-data with 'file' field",
                "response": "File processing status and metadata"
            },
            {
                "path": "/api/search",
                "method": "POST",
                "description": "Semantic search across uploaded documents",
                "body": {"query": "search text", "limit": 10, "threshold": 0.5},
                "response": "List of relevant document chunks"
            },
            {
                "path": "/api/rag/answer",
                "method": "POST",
                "description": "Ask questions using RAG pipeline",
                "body": {"query": "your question", "limit": 5, "threshold": 0.3},
                "response": "AI-generated answer with sources"
            },
            {
                "path": "/api/health",
                "method": "GET",
                "description": "Check system health status",
                "response": "Service status and model availability"
            },
            {
                "path": "/api/stats",
                "method": "GET",
                "description": "Get system usage statistics",
                "response": "Upload counts and metrics"
            }
        ]
    }
    return jsonify(docs), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "True").lower() == "true"
    
    print("\n" + "="*60)
    print("🚀 Multimodal RAG System Starting...")
    print("="*60)
    print(f"📍 Server: http://localhost:{port}")
    print(f"🔧 Debug mode: {debug}")
    print(f"📊 API Docs: http://localhost:{port}/api/docs")
    print(f"📈 Stats: http://localhost:{port}/api/stats")
    print(f"💚 Health: http://localhost:{port}/api/health")
    print("="*60 + "\n")
    
    logger.info("Server starting...")
    app.run(debug=debug, host="0.0.0.0", port=port)
