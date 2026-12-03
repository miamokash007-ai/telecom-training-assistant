"""
api/index.py — Vercel serverless entry point for the Flask application.

Vercel's Python runtime looks for an 'app' WSGI callable in this file.
We import the Flask factory from the backend package and expose it here.

Environment variables required (set in Vercel project dashboard):
  WATSONX_API_KEY
  WATSONX_URL
  WATSONX_PROJECT_ID
  FLASK_SECRET_KEY

On Vercel:
  - /tmp is the only writable directory → ChromaDB uses /tmp/vectorstore
  - Files uploaded via /api/upload are stored in /tmp/uploads
  - Persistent storage requires an external service (e.g. Supabase, Upstash)
    for production. For the college demo, /tmp is sufficient per request.
"""

import sys
import os

# Add backend/ to Python path so all existing imports work unchanged
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

# Point data directories at /tmp which is writable on Vercel
os.environ.setdefault('UPLOAD_FOLDER', '/tmp/uploads')
os.environ.setdefault('CHROMA_DB_PATH', '/tmp/vectorstore')

from app import create_app

# 'app' is the WSGI callable Vercel looks for
app = create_app()
