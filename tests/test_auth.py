from app.models import User


def test_password_is_hashed(app, user):
    u = User.query.one()
    assert "mango123" not in u.password_hash and u.password_hash.startswith("scrypt:")


def test_register_validation(anon):
    r = anon.call("POST", "/register", json={"name": "A", "email": "nope", "password": "short"})
    assert r.status_code == 422 and set(r.json["fields"]) == {"name", "email", "password"}
    assert anon.call("POST", "/register", json={"name": "Asha", "email": "a@b.co", "password": "onlyletters"}).status_code == 422
    assert anon.call("POST", "/register", json=["x"]).status_code == 400


def test_duplicate_email_ignores_case(user, anon):
    r = anon.call("POST", "/register", json={"name": "Asha", "email": "ASHA@example.com", "password": "mango123"})
    assert r.status_code == 422 and "email" in r.json["fields"]


def test_login_logout(user):
    user.call("POST", "/logout")
    assert user.call("GET", "/me").status_code == 401
    assert user.call("POST", "/login", json={"email": "asha@example.com", "password": "wrong123"}).status_code == 401
    assert user.call("POST", "/login", json={"email": "' OR 1=1 --", "password": "x"}).status_code == 401
    assert user.call("POST", "/login", json={"email": "Asha@Example.com", "password": "mango123"}).status_code == 200
    assert user.call("GET", "/me").json["user"]["name"] == "Asha"


def test_csrf_required(app):
    assert app.test_client().post("/api/login", json={"email": "a", "password": "b"}).status_code == 400


def test_pages_need_login(anon):
    for p in ("/dashboard", "/analyse", "/history", "/nutrition", "/settings"):
        r = anon.get(p)
        assert r.status_code == 302 and "/login" in r.location
    for p in ("/", "/login", "/register", "/how-it-works"):
        assert anon.get(p).status_code == 200
    assert anon.get("/missing").status_code == 404


def test_every_page_loads_when_logged_in(user):
    for p in ("/dashboard", "/analyse", "/history", "/nutrition", "/settings", "/how-it-works"):
        assert user.get(p).status_code == 200


def test_goals(user):
    assert user.call("PATCH", "/me", json={"calorie_goal": 1800}).json["user"]["calorie_goal"] == 1800
    for bad in (-5, "2000", True, None):
        assert user.call("PATCH", "/me", json={"calorie_goal": bad}).status_code == 422


def test_delete_account(app, user):
    assert user.call("DELETE", "/me", json={"password": "wrong"}).status_code == 403
    assert user.call("DELETE", "/me", json={"password": "mango123"}).status_code == 200
    assert User.query.count() == 0


def test_rate_limit(tmp_path):
    from app import create_app
    from app.extensions import db, limiter
    a = create_app({"SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path}/r.db", "WTF_CSRF_ENABLED": False, "RATELIMIT_ENABLED": True, "UPLOAD_FOLDER": str(tmp_path / "u")})
    with a.app_context():
        db.create_all()
    codes = [a.test_client().post("/api/login", json={"email": "a@b.co", "password": "x"}).status_code for _ in range(12)]
    limiter.enabled = False
    assert codes[0] == 401 and codes[-1] == 429
