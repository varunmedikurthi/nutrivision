"""Settings. Everything secret comes from environment variables (.env in development)."""
import os
from pathlib import Path
from urllib.parse import quote_plus
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def database_url():
    """DATABASE_URL wins; otherwise build a MySQL URL from the DB_* variables."""
    if url := os.getenv("DATABASE_URL"):
        return url
    if not os.getenv("DB_USER"):
        raise RuntimeError("Database is not configured. Set DB_USER, DB_PASSWORD, DB_HOST and DB_NAME in .env.")
    return (f"mysql+pymysql://{quote_plus(os.environ['DB_USER'])}:{quote_plus(os.getenv('DB_PASSWORD', ''))}"
            f"@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '3306')}/{os.getenv('DB_NAME', 'nutrivision')}?charset=utf8mb4")


class Config:
    def __init__(self):
        self.SECRET_KEY = os.getenv("SECRET_KEY")
        self.SQLALCHEMY_DATABASE_URI = database_url()
        self.SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 1800}
        self.MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "10")) * 2**20
        self.UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", str(ROOT / "uploads"))
        self.MODEL_FOLDER = os.getenv("MODEL_FOLDER", str(ROOT / "models"))
        self.SESSION_COOKIE_HTTPONLY = True
        self.SESSION_COOKIE_SAMESITE = "Lax"
        self.SESSION_COOKIE_SECURE = os.getenv("COOKIE_SECURE", "0") == "1"  # set to 1 when served over HTTPS
        self.PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 7
        self.WTF_CSRF_TIME_LIMIT = None
        self.RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
        self.ANALYSIS_TOKEN_AGE = 60 * 60 * 6
