"""
app.py — Flask application entry point for the Telecom Training Assistant.

Run (development):
    python backend/app.py

Run (production):
    gunicorn --chdir backend "app:create_app()" --bind 0.0.0.0:5000
"""

import os
from flask import Flask, send_from_directory
from flask_cors import CORS

from config import settings
from routes.upload import upload_bp
from routes.chat import chat_bp
from routes.quiz import quiz_bp
from routes.explain import explain_bp


def create_app() -> Flask:
    """Application factory — creates and configures the Flask app."""

    app = Flask(
        __name__,
        static_folder=os.path.join(os.path.dirname(__file__), '..', 'frontend'),
        static_url_path='',
    )

    # -------------------------------------------------------------------------
    # Configuration
    # -------------------------------------------------------------------------
    app.secret_key = settings.SECRET_KEY
    app.config['MAX_CONTENT_LENGTH'] = settings.MAX_UPLOAD_SIZE_BYTES

    # -------------------------------------------------------------------------
    # CORS (allow frontend on same origin or localhost during development)
    # -------------------------------------------------------------------------
    CORS(app, resources={r'/api/*': {'origins': '*'}})

    # -------------------------------------------------------------------------
    # Ensure data directories exist
    # -------------------------------------------------------------------------
    os.makedirs(settings.UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(settings.CHROMA_DB_PATH, exist_ok=True)

    # -------------------------------------------------------------------------
    # Register API Blueprints
    # -------------------------------------------------------------------------
    app.register_blueprint(upload_bp, url_prefix='/api')
    app.register_blueprint(chat_bp,   url_prefix='/api')
    app.register_blueprint(quiz_bp,   url_prefix='/api')
    app.register_blueprint(explain_bp, url_prefix='/api')

    # -------------------------------------------------------------------------
    # Serve frontend — catch-all route returns index.html
    # -------------------------------------------------------------------------
    @app.route('/')
    def index():
        return send_from_directory(app.static_folder, 'index.html')

    @app.route('/<path:path>')
    def static_files(path):
        return send_from_directory(app.static_folder, path)

    # -------------------------------------------------------------------------
    # Health check
    # -------------------------------------------------------------------------
    @app.route('/api/health')
    def health():
        missing = settings.validate()
        return {
            'status': 'ok' if not missing else 'misconfigured',
            'missing_credentials': missing,
            'ai_primary': 'Gemini ' + settings.GEMINI_MODEL,
            'ai_fallback': 'Groq ' + settings.GROQ_MODEL,
        }

    return app


if __name__ == '__main__':
    app = create_app()
    missing = settings.validate()
    if missing:
        print(f'\n⚠️  WARNING: Missing AI credentials: {missing}')
        print('   Copy .env.example to .env and fill in GEMINI_API_KEY / GROQ_API_KEY.\n')
    app.run(
        host='0.0.0.0',
        port=settings.PORT,
        debug=settings.DEBUG,
    )
