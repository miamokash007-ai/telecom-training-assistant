"""
config.py — Application configuration for the Telecom Training Assistant.

Loads all settings from environment variables (via .env file).
Import the `settings` object anywhere in the application:

    from config import settings
    print(settings.GRANITE_MODEL_ID)
"""

import os
from dotenv import load_dotenv

# Load .env file from the project root (one level above backend/)
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))


class Settings:
    """Central configuration object populated from environment variables."""

    # -------------------------------------------------------------------------
    # IBM watsonx.ai Credentials
    # -------------------------------------------------------------------------
    WATSONX_API_KEY: str = os.getenv('WATSONX_API_KEY', '')
    WATSONX_URL: str = os.getenv('WATSONX_URL', 'https://us-south.ml.cloud.ibm.com')
    WATSONX_PROJECT_ID: str = os.getenv('WATSONX_PROJECT_ID', '')

    # -------------------------------------------------------------------------
    # IBM Granite Model IDs
    # -------------------------------------------------------------------------
    GRANITE_MODEL_ID: str = os.getenv('GRANITE_MODEL_ID', 'ibm/granite-3-8b-instruct')
    GRANITE_EMBEDDING_MODEL_ID: str = os.getenv(
        'GRANITE_EMBEDDING_MODEL_ID', 'ibm/slate-30m-english-rtrvr'
    )

    # -------------------------------------------------------------------------
    # Flask Settings
    # -------------------------------------------------------------------------
    SECRET_KEY: str = os.getenv('FLASK_SECRET_KEY', 'dev-secret-change-in-production')
    DEBUG: bool = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'
    PORT: int = int(os.getenv('FLASK_PORT', '5000'))

    # -------------------------------------------------------------------------
    # File Upload Settings
    # -------------------------------------------------------------------------
    MAX_UPLOAD_SIZE_BYTES: int = int(os.getenv('MAX_UPLOAD_SIZE_MB', '50')) * 1024 * 1024
    ALLOWED_EXTENSIONS: set = set(
        os.getenv('ALLOWED_EXTENSIONS', 'pdf,txt,docx').split(',')
    )
    UPLOAD_FOLDER: str = os.path.abspath(
        os.path.join(os.path.dirname(__file__), os.getenv('UPLOAD_FOLDER', 'data/uploads'))
    )

    # -------------------------------------------------------------------------
    # Vector Store Settings
    # -------------------------------------------------------------------------
    CHROMA_DB_PATH: str = os.path.abspath(
        os.path.join(os.path.dirname(__file__), os.getenv('CHROMA_DB_PATH', 'data/vectorstore'))
    )

    # -------------------------------------------------------------------------
    # RAG Settings
    # -------------------------------------------------------------------------
    RAG_TOP_K: int = int(os.getenv('RAG_TOP_K', '5'))
    CHUNK_SIZE: int = int(os.getenv('CHUNK_SIZE', '1000'))
    CHUNK_OVERLAP: int = int(os.getenv('CHUNK_OVERLAP', '200'))

    # -------------------------------------------------------------------------
    # Validation helper
    # -------------------------------------------------------------------------
    def validate(self) -> list[str]:
        """
        Returns a list of missing required credential names.
        Call this at application startup to detect misconfiguration early.

        Usage:
            missing = settings.validate()
            if missing:
                raise EnvironmentError(f"Missing credentials: {missing}")
        """
        required = {
            'WATSONX_API_KEY': self.WATSONX_API_KEY,
            'WATSONX_URL': self.WATSONX_URL,
            'WATSONX_PROJECT_ID': self.WATSONX_PROJECT_ID,
        }
        return [name for name, value in required.items() if not value]


# Singleton instance — import this throughout the app
settings = Settings()
