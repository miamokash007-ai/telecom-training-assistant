"""
routes/upload.py — PDF and document upload endpoint.

POST /api/upload  — accepts multipart/form-data with 'file' field
GET  /api/documents — list all ingested documents
DELETE /api/documents/<filename> — remove a document
"""

import os
import uuid
from flask import Blueprint, request, jsonify

upload_bp = Blueprint('upload', __name__)

ALLOWED_EXTENSIONS = {'pdf', 'txt', 'docx'}


def _allowed(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@upload_bp.route('/upload', methods=['POST'])
def upload_document():
    """
    Accept a file upload, process it into chunks, embed and store in ChromaDB.

    Request:  multipart/form-data, field 'file'
    Response: { "status": "ok", "filename": "...", "chunks_stored": N }
    """
    from config import settings
    from services.document_processor import process_document
    from services.vector_store import add_documents

    if 'file' not in request.files:
        return jsonify({'error': 'No file part in request'}), 400

    file = request.files['file']
    if not file.filename:
        return jsonify({'error': 'No file selected'}), 400

    if not _allowed(file.filename):
        return jsonify({'error': 'File type not allowed. Upload PDF, TXT, or DOCX.'}), 400

    # Save to upload folder with a unique prefix to avoid collisions
    safe_name  = f"{uuid.uuid4().hex[:8]}_{os.path.basename(file.filename)}"
    upload_dir = settings.UPLOAD_FOLDER
    os.makedirs(upload_dir, exist_ok=True)
    save_path  = os.path.join(upload_dir, safe_name)
    file.save(save_path)

    try:
        chunks = process_document(
            save_path,
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
        )
        # Override stored filename to show the original name in the UI
        for c in chunks:
            c.filename = file.filename

        stored = add_documents(chunks)
    except Exception as e:
        # Clean up saved file on processing error
        if os.path.exists(save_path):
            os.remove(save_path)
        return jsonify({'error': f'Processing failed: {str(e)}'}), 500

    return jsonify({
        'status': 'ok',
        'filename': file.filename,
        'chunks_stored': stored,
        'message': f'Successfully processed {file.filename} into {stored} searchable chunks.',
    })


@upload_bp.route('/documents', methods=['GET'])
def list_documents():
    """Return a list of all ingested documents."""
    from services.vector_store import get_document_list
    docs = get_document_list()
    return jsonify({'documents': docs})


@upload_bp.route('/documents/<path:filename>', methods=['DELETE'])
def delete_document(filename: str):
    """Delete all chunks for a given document."""
    from services.vector_store import delete_document as vs_delete
    deleted = vs_delete(filename)
    return jsonify({'status': 'ok', 'chunks_deleted': deleted})
