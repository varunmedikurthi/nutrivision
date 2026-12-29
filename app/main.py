"""NutriVision application: FastAPI serves the REST API and the built Angular site."""
import logging
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException
from starlette.middleware.sessions import SessionMiddleware
from .config import Settings
from .deps import check_csrf
from .models import MealRecord
from .routers import analysis, auth, meals, site
from .services import images
from .services.analysis import Analyzer
from .services.recognizer import ModelUnavailable

log = logging.getLogger("nutrivision")
CSP = ("default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; media-src 'self' blob:; "
       "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'")
DOCS_CSP = "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; img-src 'self' data: https://fastapi.tiangolo.com"
FRIENDLY = {"type": "Choose breakfast, lunch, snack or dinner.", "date": "Use a date in the form YYYY-MM-DD.", "from": "Use a date in the form YYYY-MM-DD.",
            "to": "Use a date in the form YYYY-MM-DD.", "items": "Add between 1 and 25 foods.", "food_id": "Choose a food from the list."}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    os.makedirs(settings.upload_folder, exist_ok=True)
    engine = create_engine(settings.database_url, pool_pre_ping=True)

    @asynccontextmanager
    async def lifespan(app):
        try:  # delete photos that were analysed but never saved
            with Session(engine) as db:
                images.sweep(settings.upload_folder, {n for n in db.scalars(select(MealRecord.image_path)) if n}, settings.analysis_age)
        except Exception:
            log.exception("The database is not ready. Run: python setup_postgres.py")
        yield
        engine.dispose()

    app = FastAPI(title="NutriVision API", description="Food recognition and calorie estimation.", version="2.0",
                  docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json", lifespan=lifespan)
    app.state.settings, app.state.engine, app.state.analyzer = settings, engine, Analyzer(settings.model_folder)

    for r in (site.router, auth.router, analysis.router, meals.router):
        app.include_router(r, prefix="/api", dependencies=[Depends(check_csrf)])

    web = Path(settings.web_folder).resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def angular(path: str):
        """Real files are sent as they are; every other address opens the Angular app, which does its own routing."""
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "Not found.")
        f = (web / path).resolve()
        if path and f.is_relative_to(web) and f.is_file():
            return FileResponse(f)
        if not (web / "index.html").exists():
            raise HTTPException(503, "The website has not been built. Run: cd frontend, then npm install and npm run build")
        return FileResponse(web / "index.html", headers={"Cache-Control": "no-cache"})

    @app.middleware("http")
    async def protect(request: Request, call_next):
        api = request.url.path.startswith("/api/")
        length = request.headers.get("content-length", "0")
        if length.isdigit() and int(length) > settings.max_upload + 2**20:
            r = JSONResponse({"error": f"That image is too large. The limit is {settings.max_upload // 2**20} MB."}, 413)
        else:
            if api and "csrf" not in request.session:
                request.session["csrf"] = secrets.token_urlsafe(24)
            r = await call_next(request)
        if api:
            if "csrf" not in request.session:
                request.session["csrf"] = secrets.token_urlsafe(24)
            r.set_cookie("XSRF-TOKEN", request.session["csrf"], samesite="lax", secure=settings.secure_cookies)  # readable by Angular on purpose
            r.headers["Cache-Control"] = "private, no-store"
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["X-Frame-Options"] = "DENY"
        r.headers["Referrer-Policy"] = "same-origin"
        r.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
        r.headers["Content-Security-Policy"] = DOCS_CSP if request.url.path == "/api/docs" else CSP
        return r

    # added last, so it runs first and request.session exists in the middleware above
    app.add_middleware(SessionMiddleware, secret_key=settings.secret_key, session_cookie="nutrivision", max_age=60 * 60 * 24 * 7, same_site="lax", https_only=settings.secure_cookies)

    @app.exception_handler(HTTPException)
    async def http_error(request, e):
        return JSONResponse({"error": "Not found." if e.status_code == 404 else e.detail}, e.status_code)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, e):
        fields = {}
        for x in e.errors():
            name = next((str(p) for p in reversed(x["loc"]) if isinstance(p, str)), "")
            own = x["type"] == "value_error"
            fields.setdefault(name, x["msg"].removeprefix("Value error, ") if own else FRIENDLY.get(name, "This value is missing or not valid."))
        first = next(iter(fields.values()), "The request is not valid.")
        return JSONResponse({"error": first if len(fields) == 1 else "Check the highlighted fields.", "fields": fields}, 422)

    @app.exception_handler(images.BadImage)
    async def bad_image(request, e):
        return JSONResponse({"error": str(e)}, 422)

    @app.exception_handler(ModelUnavailable)
    async def no_model(request, e):
        return JSONResponse({"error": str(e)}, 503)

    @app.exception_handler(Exception)
    async def unexpected(request, e):
        log.error("Unhandled error on %s", request.url.path, exc_info=e)  # details go to the log, never to the user
        return JSONResponse({"error": "Something went wrong on the server. Try again in a moment."}, 500)

    return app
