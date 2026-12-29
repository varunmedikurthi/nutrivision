"""Registration, login and session handling."""
import re
from functools import wraps
from flask import Blueprint, abort, current_app, g, jsonify, redirect, request, session, url_for
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from .extensions import db, limiter
from .models import User
from .services import images

auth_api = Blueprint("auth_api", __name__)
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s.]{2,}$")
DUMMY_HASH = generate_password_hash("not-a-real-password")
GOALS = {"calorie_goal": (800, 6000), "protein_goal": (10, 400), "carbohydrate_goal": (20, 900), "fat_goal": (10, 300), "fibre_goal": (5, 100)}


def load_user():
    uid = session.get("uid")
    g.user = db.session.get(User, uid) if uid else None


def login_required(fn):
    @wraps(fn)
    def inner(*a, **k):
        if g.user is None:
            if request.path.startswith("/api/"):
                abort(401, "Log in to continue.")
            return redirect(url_for("pages.login", next=request.full_path.rstrip("?")))
        return fn(*a, **k)
    return inner


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Send the request as a JSON object.")
    return data


def user_json(u):
    return {"name": u.name, "email": u.email, **{k: getattr(u, k) for k in GOALS}}


def start_session(user):
    session.clear()  # a new session on login prevents session fixation
    session["uid"] = user.user_id
    session.permanent = True


@auth_api.post("/register")
@limiter.limit("10 per minute")
def register():
    d = body()
    name, email, password = (str(d.get(k) or "") for k in ("name", "email", "password"))
    name, email = " ".join(name.split()), email.strip().lower()
    errors = {}
    if not 2 <= len(name) <= 80:
        errors["name"] = "Enter your name, 2 to 80 characters."
    if len(email) > 190 or not EMAIL.match(email):
        errors["email"] = "Enter a valid email address."
    if not 8 <= len(password) <= 128:
        errors["password"] = "Use 8 to 128 characters."
    elif not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
        errors["password"] = "Include at least one letter and one number."
    if not errors and db.session.query(User.user_id).filter_by(email=email).first():
        errors["email"] = "An account with this email already exists. Log in instead."
    if errors:
        return jsonify(error="Check the highlighted fields.", fields=errors), 422
    user = User(name=name, email=email, password_hash=generate_password_hash(password))
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="Check the highlighted fields.", fields={"email": "An account with this email already exists. Log in instead."}), 422
    start_session(user)
    return jsonify(user=user_json(user)), 201


@auth_api.post("/login")
@limiter.limit("10 per minute")
def login():
    d = body()
    email, password = str(d.get("email") or "").strip().lower(), str(d.get("password") or "")
    user = User.query.filter_by(email=email).first()
    # Always check a hash, so response time does not reveal which emails are registered.
    ok = check_password_hash(user.password_hash if user else DUMMY_HASH, password[:128])
    if not (user and ok):
        return jsonify(error="That email and password do not match."), 401
    start_session(user)
    return jsonify(user=user_json(user))


@auth_api.post("/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@auth_api.get("/me")
@login_required
def me():
    return jsonify(user=user_json(g.user))


@auth_api.patch("/me")
@login_required
def update_me():
    d, errors = body(), {}
    for k, (lo, hi) in GOALS.items():
        if k in d:
            v = d[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
                errors[k] = f"Enter a number from {lo} to {hi}."
            else:
                setattr(g.user, k, round(v))
    if "name" in d:
        name = " ".join(str(d["name"]).split())
        if 2 <= len(name) <= 80:
            g.user.name = name
        else:
            errors["name"] = "Enter your name, 2 to 80 characters."
    if errors:
        db.session.rollback()
        return jsonify(error="Check the highlighted fields.", fields=errors), 422
    db.session.commit()
    return jsonify(user=user_json(g.user))


@auth_api.delete("/me")
@limiter.limit("5 per minute")
@login_required
def delete_me():
    if not check_password_hash(g.user.password_hash, str(body().get("password") or "")[:128]):
        return jsonify(error="That password is not correct.", fields={"password": "That password is not correct."}), 403
    names = [m.image_path for m in g.user.meals if m.image_path]
    db.session.delete(g.user)
    db.session.commit()
    for n in names:
        images.remove(n, current_app.config["UPLOAD_FOLDER"])
    session.clear()
    return jsonify(ok=True)
