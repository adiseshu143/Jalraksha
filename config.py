import os
from pathlib import Path

# Base directory of the application
BASE_DIR = Path(__file__).resolve().parent

def _resolve_storage_paths(base_dir: Path):
    """
    Resolve instance and uploads directory paths.
    In serverless environments (Vercel, AWS Lambda) the root project directory is read-only.
    We test write permissions and automatically use /tmp if read-only.
    """
    is_serverless = bool(
        os.environ.get('VERCEL')
        or os.environ.get('VERCEL_ENV')
        or os.environ.get('AWS_LAMBDA_FUNCTION_NAME')
        or os.environ.get('LAMBDA_TASK_ROOT')
    )
    if is_serverless:
        return Path('/tmp/instance'), Path('/tmp/uploads')

    try:
        candidate = base_dir / 'instance'
        candidate.mkdir(parents=True, exist_ok=True)
        test_file = candidate / '.write_probe'
        test_file.touch()
        test_file.unlink(missing_ok=True)
        return candidate, candidate / 'uploads'
    except (OSError, PermissionError):
        return Path('/tmp/instance'), Path('/tmp/uploads')

_STORAGE_INSTANCE, _STORAGE_UPLOADS = _resolve_storage_paths(BASE_DIR)

class Config:
    """Base application configuration."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-jalaraksha-local-only')
    
    # Instance path for SQLite DB and private uploads
    INSTANCE_PATH = _STORAGE_INSTANCE
    UPLOAD_FOLDER = _STORAGE_UPLOADS

    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f"sqlite:///{ (_STORAGE_INSTANCE / 'jalaraksha.db').as_posix() }"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = 3 * 1024 * 1024  # 3 MB limit
    ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp'}
    
    # Security & Sessions
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.environ.get('FLASK_ENV') == 'production'

    # User Authentication Requirements
    # If True, community members must be signed in via Firebase to submit reports
    REQUIRE_USER_AUTH = os.environ.get('REQUIRE_USER_AUTH', 'True').lower() in ('true', '1', 't')

    # Firebase Authentication Configuration (Web Client SDK)
    FIREBASE_API_KEY = os.environ.get('FIREBASE_API_KEY', '')
    FIREBASE_AUTH_DOMAIN = os.environ.get('FIREBASE_AUTH_DOMAIN', '')
    FIREBASE_PROJECT_ID = os.environ.get('FIREBASE_PROJECT_ID', '')
    FIREBASE_STORAGE_BUCKET = os.environ.get('FIREBASE_STORAGE_BUCKET', '')
    FIREBASE_MESSAGING_SENDER_ID = os.environ.get('FIREBASE_MESSAGING_SENDER_ID', '')
    FIREBASE_APP_ID = os.environ.get('FIREBASE_APP_ID', '')
    FIREBASE_MEASUREMENT_ID = os.environ.get('FIREBASE_MEASUREMENT_ID', '')

    FIREBASE_CONFIG = {
        'apiKey': os.environ.get('FIREBASE_API_KEY', ''),
        'authDomain': os.environ.get('FIREBASE_AUTH_DOMAIN', ''),
        'projectId': os.environ.get('FIREBASE_PROJECT_ID', ''),
        'storageBucket': os.environ.get('FIREBASE_STORAGE_BUCKET', ''),
        'messagingSenderId': os.environ.get('FIREBASE_MESSAGING_SENDER_ID', ''),
        'appId': os.environ.get('FIREBASE_APP_ID', ''),
        'measurementId': os.environ.get('FIREBASE_MEASUREMENT_ID', ''),
    }


class TestingConfig(Config):
    """Testing configuration with in-memory SQLite and disabled CSRF for test convenience."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    UPLOAD_FOLDER = BASE_DIR / 'instance' / 'test_uploads'
    REQUIRE_USER_AUTH = False
