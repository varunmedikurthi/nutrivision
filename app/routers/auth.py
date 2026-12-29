"""Registration, login, profile."""
import secrets
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from ..deps import CurrentUser, Db, RateLimit
from ..models import User
from ..schemas import DeleteAccount, Login, Profile, Register
from ..services import images

router = APIRouter(tags=["Account"])
hasher = PasswordHasher()  # Argon2id
DUMMY_HASH = hasher.hash("not-a-real-password")
GOALS = ("calorie_goal", "protein_goal", "carbohydrate_goal", "fat_goal", "fibre_goal")
TAKEN = {"error": "Check the highlighted fields.", "fields": {"email": "An account with this email already exists. Log in instead."}}


def user_json(u):
    return {"name": u.name, "email": u.email, **{k: getattr(u, k) for k in GOALS}}


def password_ok(hashed, password):
    try:
        return hasher.verify(hashed, password)
    except (Argon2Error, InvalidHashError):
        return False


def start_session(request, user):
    request.session.clear()  # a new session on login prevents session fixation
    request.session.update(uid=user.user_id, csrf=secrets.token_urlsafe(24))


@router.post("/register", status_code=201, dependencies=[Depends(RateLimit(10))])
def register(data: Register, request: Request, db: Db):
    if db.scalar(select(User.user_id).where(User.email == data.email)):
        return JSONResponse(TAKEN, 422)
    user = User(name=data.name, email=data.email, password_hash=hasher.hash(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two requests at the same moment
        db.rollback()
        return JSONResponse(TAKEN, 422)
    start_session(request, user)
    return {"user": user_json(user)}


@router.post("/login", dependencies=[Depends(RateLimit(10))])
def login(data: Login, request: Request, db: Db):
    user = db.scalar(select(User).where(User.email == data.email.strip().lower()))
    # Always check a hash, so response time does not reveal which emails are registered.
    ok = password_ok(user.password_hash if user else DUMMY_HASH, data.password)
    if not (user and ok):
        raise HTTPException(401, "That email and password do not match.")
    start_session(request, user)
    return {"user": user_json(user)}


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"ok": True}


@router.patch("/me")
def update_me(data: Profile, user: CurrentUser, db: Db):
    for k, v in data.model_dump(exclude_unset=True).items():
        if v is not None:
            setattr(user, k, v if k == "name" else round(v))
    db.commit()
    return {"user": user_json(user)}


@router.delete("/me", dependencies=[Depends(RateLimit(5))])
def delete_me(data: DeleteAccount, request: Request, user: CurrentUser, db: Db):
    if not password_ok(user.password_hash, data.password):
        return JSONResponse({"error": "That password is not correct.", "fields": {"password": "That password is not correct."}}, 403)
    names = [m.image_path for m in user.meals if m.image_path]
    db.delete(user)
    db.commit()
    for n in names:
        images.remove(n, request.app.state.settings.upload_folder)
    request.session.clear()
    return {"ok": True}
