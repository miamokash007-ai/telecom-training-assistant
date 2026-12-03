"""
config.py — Application configuration for the Telecom Training Assistant.

AI Backend:
  Primary  → Google Gemini  (GEMINI_API_KEY)
  Fallback → Groq / LLaMA   (GROQ_API_KEY)

Loads all settings from .env file (project root).
Import the singleton anywhere:

    from config import settings
"""

import os
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))


class Settings:
    # -------------------------------------------------------------------------
    # Gemini (primary AI)
    # -------------------------------------------------------------------------
    GEMINI_API_KEY: str  = os.getenv('GEMINI_API_KEY', '')
    GEMINI_MODEL: str    = os.getenv('GEMINI_MODEL', 'gemini-flash-lite-latest')

    # -------------------------------------------------------------------------
    # Groq (fallback AI)
    # -------------------------------------------------------------------------
    GROQ_API_KEY: str  = os.getenv('GROQ_API_KEY', '')
    GROQ_MODEL: str    = os.getenv('GROQ_MODEL', 'qwen/qwen3.8-27b')

    # -------------------------------------------------------------------------
    # Flask
    # -------------------------------------------------------------------------
    SECRET_KEY: str = os.getenv('FLASK_SECRET_KEY', 'dev-secret-change-me')
    DEBUG: bool     = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'
    PORT: int       = int(os.getenv('FLASK_PORT', '5000'))

    # -------------------------------------------------------------------------
    # File upload
    # -------------------------------------------------------------------------
    MAX_UPLOAD_SIZE_BYTES: int = int(os.getenv('MAX_UPLOAD_SIZE_MB', '50')) * 1024 * 1024
    ALLOWED_EXTENSIONS: set   = set(os.getenv('ALLOWED_EXTENSIONS', 'pdf,txt,docx').split(','))
    UPLOAD_FOLDER: str = os.path.abspath(
        os.path.join(os.path.dirname(__file__), os.getenv('UPLOAD_FOLDER', 'data/uploads'))
    )

    # -------------------------------------------------------------------------
    # Vector store (TF-IDF JSON store)
    # -------------------------------------------------------------------------
    CHROMA_DB_PATH: str = os.path.abspath(
        os.path.join(os.path.dirname(__file__), os.getenv('CHROMA_DB_PATH', 'data/vectorstore'))
    )

    # -------------------------------------------------------------------------
    # RAG
    # -------------------------------------------------------------------------
    RAG_TOP_K: int    = int(os.getenv('RAG_TOP_K', '5'))
    CHUNK_SIZE: int   = int(os.getenv('CHUNK_SIZE', '1000'))
    CHUNK_OVERLAP: int = int(os.getenv('CHUNK_OVERLAP', '200'))

    # -------------------------------------------------------------------------
    # Validation
    # -------------------------------------------------------------------------
    def validate(self) -> list:
        """Return list of missing required credential names."""
        missing = []
        if not self.GEMINI_API_KEY and not self.GROQ_API_KEY:
            missing.append('GEMINI_API_KEY (and/or GROQ_API_KEY as fallback)')
        return missing


settings = Settings()
