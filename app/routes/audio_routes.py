# app/routes/audio_routes.py
# Audio upload and search endpoints

from flask import Blueprint, request, jsonify
import os
from werkzeug.utils import secure_filename
from app.utils.audio_processor import audio_processor
from app.utils.clap_service import clap_service
from app.utils.embedding_service import embedding_service
from app.utils.vector_db import vector_db
from app.config import Config
from auth import require_auth, get_current_user_id

audio_bp = Blueprint("audio", __name__, url_prefix="/api/audio")

# Allowed audio extensions
AUDIO_ALLOWED = {"mp3", "wav", "m4a", "ogg", "flac"}

def allowed_audio_file(filename):
    """Check if file has allowed audio extension"""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in AUDIO_ALLOWED


@audio_bp.route("/upload", methods=["POST"])
def upload_audio():
    """
    Upload and process audio file
    - Transcribe with Whisper
    - Generate text embeddings from transcript
    - Generate CLAP audio embeddings
    """
    try:
        # Validate file
        if "file" not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400
        
        file = request.files["file"]
        
        if not file.filename or not allowed_audio_file(file.filename):
            return jsonify({
                "success": False, 
                "error": f"Unsupported audio format. Allowed: {', '.join(AUDIO_ALLOWED)}"
            }), 400

        # Save file
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        filename = secure_filename(file.filename)
        filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
        file.save(filepath)
        file_size = os.path.getsize(filepath)
        
        print(f"Processing audio file: {filename}")

        # Register file in database
        file_ext = filename.rsplit(".", 1)[1].lower()
        meta_result = vector_db.store_file_metadata(
            filename, 
            file_ext, 
            file_size, 
            {"modality": "audio"}
        )
        
        if not meta_result["success"]:
            return jsonify({"success": False, "error": meta_result["error"]}), 500
        
        file_id = meta_result["file_id"]
        vector_db.update_file_status(file_id, "processing")

        # Step 1: Transcribe audio with Whisper
        print("Transcribing audio...")
        transcription = audio_processor.transcribe(filepath)
        segments = transcription["segments"]
        duration = transcription.get("duration", 0)
        language = transcription.get("language", "unknown")
        
        print(f"Transcription complete: {len(segments)} segments, {duration:.2f}s, language: {language}")

        # Store transcripts
        transcript_count = vector_db.store_audio_transcripts(file_id, segments)
        print(f"Stored {transcript_count} transcript segments")

        # Step 2: Generate text embeddings for transcript chunks (384-dim)
        text_chunks = [s["text"] for s in segments if s["text"].strip()]
        text_embedding_count = 0
        
        if text_chunks:
            print(f"Generating text embeddings for {len(text_chunks)} chunks...")
            text_embeddings = embedding_service.generate_embeddings(text_chunks)
            
            # Store in document_embeddings table
            items = []
            for seg, emb in zip([s for s in segments if s["text"].strip()], text_embeddings):
                items.append({
                    "content": seg["text"],
                    "embedding": emb,
                    "metadata": {
                        "file_id": file_id,
                        "modality": "audio_transcript",
                        "start_sec": seg["start"],
                        "end_sec": seg["end"],
                        "language": language
                    }
                })
            
            result = vector_db.store_embeddings_batch(items)
            text_embedding_count = result.get("count", 0)
            print(f"Stored {text_embedding_count} text embeddings")

        # Step 3: Generate CLAP embeddings for audio segments (512-dim)
        print("Generating CLAP audio embeddings...")
        # Create spans from segments that have text
        spans = [{"start": s["start"], "end": s["end"]} for s in segments if s["text"].strip()]
        
        if spans:
            # Encode audio chunks based on whisper segments
            print(f"Encoding {len(spans)} audio chunks for CLAP...")
            clap_embeddings = clap_service.encode_audio_chunks(filepath, spans)
            
            # Store CLAP embeddings
            clap_count = vector_db.store_clap_embeddings(file_id, spans, clap_embeddings)
            print(f"Stored {clap_count} CLAP embeddings")
        else:
            clap_count = 0
            print("No valid audio segments to encode for CLAP.")


        # Update file status
        vector_db.update_file_status(file_id, "completed")

        return jsonify({
            "success": True,
            "message": "Audio processed successfully",
            "data": {
                "file_id": file_id,
                "filename": filename,
                "duration": duration,
                "language": language,
                "segments": len(segments),
                "transcript_chunks": len(text_chunks),
                "text_embeddings_stored": text_embedding_count,
                "clap_embeddings_stored": clap_count
            }
        }), 200

    except Exception as e:
        print(f"Audio upload error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": f"Processing failed: {str(e)}"
        }), 500


@audio_bp.route("/search/text-to-audio", methods=["POST"])
def search_text_to_audio():
    """
    Search audio content using text query via CLAP embeddings
    """
    try:
        data = request.get_json(force=True)
        query = data.get("query", "").strip()
        limit = int(data.get("limit", 10))
        threshold = float(data.get("threshold", 0.2))

        if not query:
            return jsonify({"success": False, "error": "Empty query"}), 400

        print(f"Text-to-audio search: '{query}' (limit={limit}, threshold={threshold})")

        # Encode query text with CLAP
        query_embedding = clap_service.encode_text([query])[0]

        # Search CLAP audio embeddings
        matches = vector_db.search_clap_text_to_audio(
            query_embedding, 
            limit=limit, 
            threshold=threshold
        )

        return jsonify({
            "success": True,
            "query": query,
            "results_count": len(matches),
            "results": matches
        }), 200

    except Exception as e:
        print(f"Text-to-audio search error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": f"Search failed: {str(e)}"
        }), 500
