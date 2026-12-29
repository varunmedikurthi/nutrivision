"""Settings. Everything secret comes from environment variables (.env in development)."""
import os
from pathlib import Path
from urllib.parse import quote_plus
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def database_url():
    """DATABASE_URL wins; otherwise build a PostgreSQL URL from the DB_* variables."""
    if url := os.getenv("DATABASE_URL"):
        return url
    if not os.getenv("DB_USER"):
        raise RuntimeError("The database is not configured. Run: python setup_postgres.py")
    return (f"postgresql+psycopg://{quote_plus(os.environ['DB_USER'])}:{quote_plus(os.getenv('DB_PASSWORD', ''))}"
            f"@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '5432')}/{os.getenv('DB_NAME', 'nutrivision')}")


class Settings:
    def __init__(self, **overrides):
        self.secret_key = os.getenv("SECRET_KEY", "")
        self.database_url = overrides.pop("database_url", None) or database_url()
        self.max_upload = int(os.getenv("MAX_UPLOAD_MB", "10")) * 2**20
        self.upload_folder = os.getenv("UPLOAD_FOLDER", str(ROOT / "uploads"))
        self.model_folder = os.getenv("MODEL_FOLDER", str(ROOT / "models"))
        self.web_folder = str(ROOT / "app" / "web")  # the built Angular site
        self.secure_cookies = os.getenv("COOKIE_SECURE", "0") == "1"  # set to 1 when served over HTTPS
        self.analysis_age = 60 * 60 * 6
        self.rate_limits = True
        for k, v in overrides.items():
            setattr(self, k, v)
        if not self.secret_key:
            raise RuntimeError("SECRET_KEY is not set. Run setup_postgres.py, or copy .env.example to .env and fill it in.")
