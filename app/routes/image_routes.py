# app/routes/image_routes.py
# Image upload and search endpoints

from flask import Blueprint, request, jsonify
import os
from werkzeug.utils import secure_filename
from app.utils.image_processor import image_processor
from app.utils.clip_service import clip_service
from app.utils.embedding_service import embedding_service
from app.utils.vector_db import vector_db
from app.config import Config
from auth import require_auth, get_current_user_id

image_bp = Blueprint("image", __name__, url_prefix="/api/image")

# Allowed image extensions
IMAGE_ALLOWED = {"jpg", "jpeg", "png", "webp", "bmp", "gif"}

def allowed_image_file(filename):
    """Check if file has allowed image extension"""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in IMAGE_ALLOWED


@image_bp.route("/upload", methods=["POST"])
def upload_image():
    """
    Upload and process image file
    - Extract text with PaddleOCR
    - Generate CLIP image embeddings
    - Generate text embeddings from OCR text
    """
    try:
        # Validate file
        if "file" not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400
        
        file = request.files["file"]
        
        if not file.filename or not allowed_image_file(file.filename):
            return jsonify({
                "success": False, 
                "error": f"Unsupported image format. Allowed: {', '.join(IMAGE_ALLOWED)}"
            }), 400

        # Save file
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        filename = secure_filename(file.filename)
        filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
        file.save(filepath)
        file_size = os.path.getsize(filepath)
        
        print(f"Processing image file: {filename}")

        # Get image info
        img_info = image_processor.get_image_info(filepath)

        # Register file in database
        file_ext = filename.rsplit(".", 1)[1].lower()
        meta_result = vector_db.store_file_metadata(
            filename, 
            file_ext, 
            file_size, 
            {
                "modality": "image",
                "width": img_info["width"],
                "height": img_info["height"],
                "format": img_info["format"]
            }
        )
        
        if not meta_result["success"]:
            return jsonify({"success": False, "error": meta_result["error"]}), 500
        
        file_id = meta_result["file_id"]
        vector_db.update_file_status(file_id, "processing")

        # Step 1: Extract text with OCR
        print("Extracting text with PaddleOCR...")
        ocr_result = image_processor.extract_text(filepath)
        ocr_texts = ocr_result.get("text", [])
        full_text = ocr_result.get("full_text", "")
        
        print(f"OCR complete: {len(ocr_texts)} text regions found")

        # Store OCR text with bounding boxes
        ocr_count = vector_db.store_ocr_text(file_id, ocr_texts)
        print(f"Stored {ocr_count} OCR text entries")

        # Step 2: Generate text embeddings from OCR text (384-dim)
        text_embedding_count = 0
        if full_text.strip():
            print("Generating text embeddings from OCR...")
            text_embeddings = embedding_service.generate_embeddings([full_text])
            
            items = [{
                "content": full_text,
                "embedding": text_embeddings[0],
                "metadata": {
                    "file_id": file_id,
                    "modality": "image_ocr",
                    "filename": filename
                }
            }]
            
            result = vector_db.store_embeddings_batch(items)
            text_embedding_count = result.get("count", 0)
            print(f"Stored {text_embedding_count} text embeddings")

        # Step 3: Generate CLIP image embeddings (512-dim)
        print("Generating CLIP image embeddings...")
        clip_embeddings = clip_service.encode_images([filepath])
        
        if clip_embeddings:
            clip_count = vector_db.store_clip_image_embeddings(
                file_id, 
                clip_embeddings,
                {"filename": filename}
            )
            print(f"Stored {clip_count} CLIP embeddings")
        else:
            clip_count = 0

        # Update file status
        vector_db.update_file_status(file_id, "completed")

        return jsonify({
            "success": True,
            "message": "Image processed successfully",
            "data": {
                "file_id": file_id,
                "filename": filename,
                "width": img_info["width"],
                "height": img_info["height"],
                "format": img_info["format"],
                "ocr_text_regions": len(ocr_texts),
                "full_text_length": len(full_text),
                "text_embeddings_stored": text_embedding_count,
                "clip_embeddings_stored": clip_count
            }
        }), 200

    except Exception as e:
        print(f"Image upload error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": f"Processing failed: {str(e)}"
        }), 500


@image_bp.route("/search/text-to-image", methods=["POST"])
def search_text_to_image():
    """
    Search images using text query via CLIP embeddings
    """
    try:
        data = request.get_json(force=True)
        query = data.get("query", "").strip()
        limit = int(data.get("limit", 10))
        threshold = float(data.get("threshold", 0.2))

        if not query:
            return jsonify({"success": False, "error": "Empty query"}), 400

        print(f"Text-to-image search: '{query}' (limit={limit}, threshold={threshold})")

        # Encode query text with CLIP
        query_embedding = clip_service.encode_text([query])[0]

        # Search CLIP image embeddings
        matches = vector_db.search_clip_text_to_image(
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
        print(f"Text-to-image search error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": f"Search failed: {str(e)}"
        }), 500


@image_bp.route("/search/image-to-image", methods=["POST"])
def search_image_to_image():
    """
    Find similar images by uploading a query image
    """
    try:
        if "file" not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400
        
        file = request.files["file"]
        
        if not file.filename or not allowed_image_file(file.filename):
            return jsonify({"success": False, "error": "Invalid image file"}), 400

        # Save temporary file
        temp_path = os.path.join(Config.UPLOAD_FOLDER, f"temp_{secure_filename(file.filename)}")
        file.save(temp_path)

        print(f"Image-to-image search with: {file.filename}")

        # Encode query image with CLIP
        query_embedding = clip_service.encode_images([temp_path])[0]

        # Search similar images
        limit = int(request.form.get("limit", 10))
        threshold = float(request.form.get("threshold", 0.3))

        matches = vector_db.search_clip_image_to_image(
            query_embedding,
            limit=limit,
            threshold=threshold
        )

        # Clean up temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)

        return jsonify({
            "success": True,
            "query_image": file.filename,
            "results_count": len(matches),
            "results": matches
        }), 200

    except Exception as e:
        print(f"Image-to-image search error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": f"Search failed: {str(e)}"
        }), 500
