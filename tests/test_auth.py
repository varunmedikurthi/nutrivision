import pytest
from sqlalchemy import func, select
from app.config import Settings
from app.main import create_app
from app.models import Base, User
from conftest import Browser


def test_password_is_hashed(user, db):
    u = db.scalars(select(User)).one()
    assert "mango123" not in u.password_hash and u.password_hash.startswith("$argon2id$")


def test_register_validation(anon):
    r = anon.call("POST", "/register", json={"name": "A", "email": "nope", "password": "short"})
    assert r.status_code == 422 and set(r.json()["fields"]) == {"name", "email", "password"}
    assert r.json()["fields"]["password"] == "Use 8 to 128 characters."
    assert set(anon.call("POST", "/register", json={}).json()["fields"]) == {"name", "email", "password"}
    assert anon.call("POST", "/register", json={"name": "Asha", "email": "a@b.co", "password": "onlyletters"}).status_code == 422
    assert anon.call("POST", "/register", json=["x"]).status_code == 422


def test_duplicate_email_ignores_case(user, anon):
    r = anon.call("POST", "/register", json={"name": "Asha", "email": "ASHA@example.com", "password": "mango123"})
    assert r.status_code == 422 and "email" in r.json()["fields"]


def test_login_logout(user):
    user.call("POST", "/logout")
    assert user.call("GET", "/session").json()["user"] is None
    assert user.call("GET", "/meal-history").status_code == 401
    assert user.call("POST", "/login", json={"email": "asha@example.com", "password": "wrong123"}).status_code == 401
    assert user.call("POST", "/login", json={"email": "' OR 1=1 --", "password": "x"}).status_code == 401
    assert user.call("POST", "/login", json={"email": "Asha@Example.com", "password": "mango123"}).status_code == 200
    assert user.call("GET", "/session").json()["user"]["name"] == "Asha"


def test_csrf_required(user):
    assert user.c.post("/api/logout").status_code == 403
    assert user.c.post("/api/logout", headers={"X-XSRF-TOKEN": "guess"}).status_code == 403
    assert user.call("GET", "/session").json()["user"]


def test_every_private_route_needs_login(anon):
    for m, p in (("GET", "/foods"), ("GET", "/meal-history"), ("GET", "/nutrition-summary"), ("GET", "/export.csv"), ("GET", "/meals/1"), ("GET", "/meals/1/image"),
                 ("DELETE", "/meals/1"), ("POST", "/analyze-food")):
        assert anon.call(m, p).status_code == 401, p


def test_goals(user):
    assert user.call("PATCH", "/me", json={"calorie_goal": 1800}).json()["user"]["calorie_goal"] == 1800
    for bad in (-5, "2000", True):
        assert user.call("PATCH", "/me", json={"calorie_goal": bad}).status_code == 422


def test_delete_account(user, db):
    assert user.call("DELETE", "/me", json={"password": "wrong"}).status_code == 403
    assert user.call("DELETE", "/me", json={"password": "mango123"}).status_code == 200
    assert db.scalar(select(func.count()).select_from(User)) == 0


def test_rate_limit(tmp_path):
    a = create_app(Settings(database_url=f"sqlite:///{tmp_path}/r.db", upload_folder=str(tmp_path / "u")))
    Base.metadata.create_all(a.state.engine)
    b = Browser(a)
    codes = [b.call("POST", "/login", json={"email": "a@b.co", "password": "x"}).status_code for _ in range(12)]
    assert codes[0] == 401 and codes[-1] == 429


def test_public_information(anon):
    a = anon.call("GET", "/about").json()
    assert a["count"] == 174 and len(a["plate"]) == 5 and a["report"]["test_images"] == 28695


@pytest.mark.parametrize("p", ["/api/none", "/api"])
def test_unknown_api_address(anon, p):
    r = anon.c.get(p)
    assert r.status_code == 404 and r.json() == {"error": "Not found."}


def test_angular_site_is_served(app, anon):
    r = anon.c.get("/history")
    assert r.status_code == 200 and "<app-root" in r.text and "default-src 'self'" in r.headers["content-security-policy"]
    assert "<app-root" in anon.c.get("/%2e%2e/config.py").text  # cannot read files outside the site folder
