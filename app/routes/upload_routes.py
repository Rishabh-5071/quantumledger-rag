# app/routes/upload_routes.py
# API routes for file upload and processing - WITH AUTHENTICATION


import os
from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename
from app.utils.document_processor import document_processor
from app.utils.embedding_service import embedding_service
from app.utils.vector_db import vector_db
from app.utils.error_handler import error_handler
from app.config import Config

# ← ADD THESE IMPORTS
from auth import require_auth, get_current_user_id


# Create Blueprint
upload_bp = Blueprint("upload", __name__, url_prefix="/api")


# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc', 'png', 'jpg', 'jpeg', 'txt'}


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS



@upload_bp.route('/upload', methods=['POST'])
@require_auth  # ← ADD THIS DECORATOR
def upload_file():
    """
    Upload and process a single file
    
    Expected: multipart/form-data with 'file' field
    Returns: JSON with processing results
    
    **NOW REQUIRES AUTHENTICATION** - Files are user-specific
    """
    # ← ADD THIS: Get authenticated user ID
    user_id = get_current_user_id()
    print(f"\n📤 Upload request from user: {user_id}")
    
    file_path = None
    file_id = None
    
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No file provided'
            }), 400
        
        file = request.files['file']
        
        # Check if filename is empty
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'No file selected'
            }), 400
        
        # Validate file type
        if not allowed_file(file.filename):
            return jsonify({
                'success': False,
                'error': f'File type not allowed. Supported: {", ".join(ALLOWED_EXTENSIONS)}'
            }), 400
        
        # Secure the filename
        filename = secure_filename(file.filename)
        
        # Create uploads directory if it doesn't exist
        upload_folder = Config.UPLOAD_FOLDER
        os.makedirs(upload_folder, exist_ok=True)
        
        # Save file temporarily
        file_path = os.path.join(upload_folder, filename)
        file.save(file_path)
        
        print(f"\n📄 Processing file: {filename}")
        
        # Get file size
        file_size = os.path.getsize(file_path)
        file_type = filename.rsplit('.', 1)[1].lower()
        
        print(f"File type: {file_type}")
        print(f"File size: {file_size / 1024:.1f} KB")
        
        # ← MODIFIED: Store file metadata with user_id
        metadata_result = vector_db.store_file_metadata(
            filename=filename,
            file_type=file_type,
            file_size=file_size,
            user_id=user_id  # ← ADD THIS PARAMETER
        )
        
        if not metadata_result['success']:
            raise Exception(f"Failed to store metadata: {metadata_result['error']}")
        
        file_id = metadata_result['file_id']
        print(f"File ID: {file_id} (User: {user_id})")
        
        # Update status to processing
        vector_db.update_file_status(file_id, 'processing')
        
        # Process the document
        print("Processing document...")
        processing_result = document_processor.process_file(file_path)
        
        if not processing_result['success']:
            raise Exception(f"Processing failed: {processing_result['error']}")
        
        # Extract text content
        content = processing_result['content']
        page_count = processing_result.get('page_count', 1)
        
        print(f"Extracted text length: {len(content)} characters")
        print(f"Pages: {page_count}")
        
        # Check if content is empty
        if not content or len(content.strip()) < 10:
            return jsonify({
                'success': False,
                'error': 'No text content could be extracted from file'
            }), 400
        
        # Chunk the text
        print("Chunking text...")
        chunks = document_processor.chunk_text(content, chunk_size=512, overlap=50)
        print(f"Created {len(chunks)} chunks")
        
        # Generate embeddings for each chunk
        print("Generating embeddings...")
        embeddings = embedding_service.generate_embeddings(chunks)
        print(f"Generated {len(embeddings)} embeddings")
        
        # ← MODIFIED: Prepare batch data with user_id
        batch_items = []
        for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            batch_items.append({
                'content': chunk,
                'embedding': embedding,
                'metadata': {
                    'file_id': file_id,
                    'filename': filename,
                    'file_type': file_type,
                    'chunk_index': idx,
                    'total_chunks': len(chunks),
                    'page_count': page_count
                },
                'user_id': user_id  # ← ADD THIS
            })
        
        # Store all embeddings in database
        print("Storing embeddings in database...")
        storage_result = vector_db.store_embeddings_batch(batch_items)
        
        if not storage_result['success']:
            raise Exception(f"Storage failed: {storage_result['error']}")
        
        # Update status to completed
        vector_db.update_file_status(file_id, 'completed')
        
        # Clean up: remove temporary file
        try:
            os.remove(file_path)
        except:
            pass  # File cleanup is not critical
        
        print(f"✓ File processed successfully (ID: {file_id}, User: {user_id})\n")
        
        # Return success response
        return jsonify({
            'success': True,
            'message': 'File processed successfully',
            'data': {
                'file_id': file_id,
                'filename': filename,
                'file_type': file_type,
                'file_size': file_size,
                'page_count': page_count,
                'chunks_count': len(chunks),
                'embeddings_stored': storage_result['count'],
                'user_id': user_id  # ← ADD THIS
            }
        }), 200
        
    except Exception as e:
        # Update file status to failed if we have file_id
        if file_id:
            try:
                vector_db.update_file_status(file_id, 'failed')
            except:
                pass
        
        # Clean up file if it exists
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass
        
        print(f"Upload error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        response, status = error_handler.format_error(e, "File upload failed")
        return jsonify(response), status



@upload_bp.route('/status/<int:file_id>', methods=['GET'])
@require_auth  # ← ADD THIS DECORATOR
def get_file_status(file_id):
    """
    Get processing status of an uploaded file
    **NOW REQUIRES AUTHENTICATION** - Only returns status for user's own files
    
    Args:
        file_id: ID of the uploaded file
        
    Returns:
        JSON with file status
    """
    # ← ADD THIS: Get authenticated user ID
    user_id = get_current_user_id()
    
    try:
        print(f"\n📊 Checking status for file ID: {file_id} (User: {user_id})")
        
        # ← MODIFIED: Query file metadata with user_id filter
        response = vector_db.client.table('uploaded_files')\
            .select('*')\
            .eq('id', file_id)\
            .eq('user_id', user_id)\
            .execute()  # ← ADD USER FILTER
        
        if not response.data:
            return jsonify({
                'success': False,
                'error': 'File not found or unauthorized'
            }), 404
        
        file_data = response.data[0]
        print(f"✓ Status: {file_data.get('processing_status')}\n")
        
        return jsonify({
            'success': True,
            'data': file_data
        }), 200
        
    except Exception as e:
        print(f"Status check error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        response, status = error_handler.format_error(e, "Failed to check file status")
        return jsonify(response), status


@upload_bp.route('/debug-auth', methods=['GET'])
def debug_auth():
    """Debug authentication issues"""
    auth_header = request.headers.get('Authorization')
    token = auth_header.split(' ')[1] if auth_header and auth_header.startswith('Bearer ') else None
    
    try:
        # Try verification
        from auth import verify_token
        user_id = verify_token(token)
        return jsonify({
            'success': True,
            'user_id': user_id,
            'token_preview': token[:20] + '...' if token else None
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'token_preview': token[:20] + '...' if token else None
        })
