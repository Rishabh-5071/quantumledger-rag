# app/utils/models.py
# Central models initialization

class Models:
    """Container for all loaded models"""
    
    def __init__(self):
        """Initialize models container"""
        self.embedding_model = None
        self.whisper_model = None
        self.clap_model = None
        self.clip_model = None
        self.ocr_model = None
        self.llm_service = None
        
        print("Initializing models...")
        self._load_models()
        print("✓ Models initialized")
    
    def _load_models(self):
        """Load all models (lazy loading through service imports)"""
        # Models are loaded by their respective services
        # This just ensures all services are imported
        from app.utils.embedding_service import embedding_service
        from app.utils.audio_processor import audio_processor
        from app.utils.clip_service import clip_service
        from app.utils.clap_service import clap_service
        from app.utils.image_processor import image_processor
        from app.utils.llm_service import llm_service
        
        # Store references
        self.embedding_model = embedding_service
        self.audio_processor = audio_processor
        self.clip_service = clip_service
        self.clap_service = clap_service
        self.image_processor = image_processor
        self.llm_service = llm_service

# Singleton instance
models = Models()
