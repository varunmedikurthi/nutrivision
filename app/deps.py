"""Shared pieces used by the routes: database session, current user, CSRF check, rate limit, signed tokens."""
import secrets
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Annotated
from fastapi import Depends, Header, HTTPException, Request
from itsdangerous import BadSignature, URLSafeTimedSerializer
from sqlalchemy.orm import Session
from .models import User


def get_db(request: Request):
    with Session(request.app.state.engine, expire_on_commit=False) as session:
        yield session


Db = Annotated[Session, Depends(get_db)]


def optional_user(request: Request, db: Db) -> User | None:
    uid = request.session.get("uid")
    return db.get(User, uid) if uid else None


def current_user(user: Annotated[User | None, Depends(optional_user)]) -> User:
    if user is None:
        raise HTTPException(401, "Log in to continue.")
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def check_csrf(request: Request, x_xsrf_token: Annotated[str | None, Header()] = None):
    """Angular copies the XSRF-TOKEN cookie into this header. Another website cannot read the cookie, so it cannot do the same."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    want = request.session.get("csrf")
    if not want or not x_xsrf_token or not secrets.compare_digest(want.encode(), x_xsrf_token.encode()):
        raise HTTPException(403, "Your session has changed. Refresh the page and try again.")


class RateLimit:
    """At most `times` calls per minute from one address. Kept in memory, so use one server process or a shared store."""
    def __init__(self, times):
        self.times, self.calls, self.lock = times, defaultdict(deque), Lock()

    def __call__(self, request: Request):
        if not request.app.state.settings.rate_limits:
            return
        now, key = time.monotonic(), request.client.host if request.client else ""
        with self.lock:
            q = self.calls[key]
            while q and q[0] < now - 60:
                q.popleft()
            if len(q) >= self.times:
                raise HTTPException(429, "Too many attempts. Wait a minute, then try again.")
            q.append(now)


def sign(request, kind, user, data):
    return URLSafeTimedSerializer(request.app.state.settings.secret_key, salt=kind).dumps({**data, "u": user.user_id})


def unsign(request, kind, user, token):
    """Read back something this server signed for this user. Confidence scores cannot be made up by the browser."""
    s = request.app.state.settings
    try:
        d = URLSafeTimedSerializer(s.secret_key, salt=kind).loads(token, max_age=s.analysis_age)
    except BadSignature:
        d = {}
    if d.get("u") != user.user_id:
        raise HTTPException(400, "This analysis has expired. Analyse the photo again.")
    return d
