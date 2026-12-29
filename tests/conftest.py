"""Fixtures. Set TEST_DATABASE_URL to run against PostgreSQL; without it a temporary SQLite file is used."""
import io
import os
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import event
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("SECRET_KEY", "test-only-secret-key")
from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import Base  # noqa: E402
from app.seed import seed_foods  # noqa: E402


@pytest.fixture
def app(tmp_path):
    url = os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp_path}/t.db")
    a = create_app(Settings(database_url=url, upload_folder=str(tmp_path / "up"), rate_limits=False))
    engine = a.state.engine
    if url.startswith("sqlite"):
        event.listen(engine, "connect", lambda c, _: c.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        seed_foods(s)
    yield a
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db(app):
    with Session(app.state.engine) as s:
        yield s


class Browser:
    """A client that returns the XSRF cookie in a header, the way Angular does."""
    def __init__(self, app):
        self.c = TestClient(app, raise_server_exceptions=False)
        self.c.get("/api/session")

    def call(self, method, path, **k):
        return self.c.request(method, "/api" + path, headers={"X-XSRF-TOKEN": self.c.cookies.get("XSRF-TOKEN", "")}, **k)

    def signup(self, email="asha@example.com", password="mango123"):
        r = self.call("POST", "/register", json={"name": "Asha", "email": email, "password": password})
        assert r.status_code == 201, r.text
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
