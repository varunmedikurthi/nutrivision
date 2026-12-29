"""Fixtures. Set TEST_DATABASE_URL to run against MySQL; without it a temporary SQLite file is used."""
import io
import os
import re
import sys
from pathlib import Path
import pytest
from flask import g
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("SECRET_KEY", "test-only")
os.environ.setdefault("DATABASE_URL", "sqlite://")
from app import create_app  # noqa: E402
from app.cli import seed_foods  # noqa: E402
from app.extensions import db  # noqa: E402


@pytest.fixture
def app(tmp_path):
    a = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp_path}/t.db"),
                    "UPLOAD_FOLDER": str(tmp_path / "up"), "RATELIMIT_ENABLED": False})
    with a.app_context():
        db.drop_all()
        db.create_all()
        seed_foods()
        yield a
        db.session.remove()
        db.drop_all()


class Browser:
    """A client that sends the CSRF token the way the pages do."""
    def __init__(self, app):
        self.c = app.test_client()
        self.refresh()

    @staticmethod
    def fresh_context():
        """The fixture keeps one app context open, so clear what a real request would start without."""
        for k in list(g):
            g.pop(k)
        db.session.remove()

    def get(self, path):
        self.fresh_context()
        return self.c.get(path)

    def refresh(self):
        html = self.get("/how-it-works").get_data(as_text=True)
        self.h = {"X-CSRFToken": re.search(r'csrf-token" content="([^"]+)', html).group(1)}

    def call(self, method, path, **k):
        self.fresh_context()
        r = self.c.open("/api" + path, method=method, headers=self.h, **k)
        db.session.remove()
        if path in ("/register", "/login", "/logout"):
            self.refresh()
        return r

    def signup(self, email="asha@example.com", password="mango123"):
        r = self.call("POST", "/register", json={"name": "Asha", "email": email, "password": password})
        assert r.status_code == 201, r.json
        return self


@pytest.fixture
def anon(app):
    return Browser(app)


@pytest.fixture
def user(app):
    return Browser(app).signup()


@pytest.fixture
def other(app):
    return Browser(app).signup("ravi@example.com")


def picture(fmt="JPEG", size=(320, 240), color=(200, 120, 40)):
    b = io.BytesIO()
    Image.new("RGB", size, color).save(b, fmt)
    b.seek(0)
    return b
