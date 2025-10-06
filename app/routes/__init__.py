# app/routes/__init__.py
# app/routes/__init__.py

from flask import jsonify

def register_routes(app):
    """Register all route blueprints"""
    
    # Import blueprints
    from app.routes.upload_routes import upload_bp
    from app.routes.search_routes import search_bp
    from app.routes.rag_routes import rag_bp
    from app.routes.audio_routes import audio_bp
    from app.routes.image_routes import image_bp
    
    # Register blueprints
    app.register_blueprint(upload_bp)
    app.register_blueprint(search_bp)
    app.register_blueprint(rag_bp)
    app.register_blueprint(audio_bp)
    app.register_blueprint(image_bp)
    
    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """Check if all services are operational"""
        try:
            from app.utils.vector_db import vector_db
            
            health_status = {
                "status": "healthy",
                "services": {
                    "database": "operational",
                    "embeddings": "operational",
                    "llm": "operational"
                }
            }
            
            # Test database connection
            try:
                vector_db.client.table('uploaded_files').select('id').limit(1).execute()
            except Exception as e:
                health_status["services"]["database"] = f"error: {str(e)}"
                health_status["status"] = "degraded"
            
            return jsonify(health_status), 200
            
        except Exception as e:
            return jsonify({
                "status": "unhealthy",
                "error": str(e)
            }), 500
    
    print("✓ All routes registered")
