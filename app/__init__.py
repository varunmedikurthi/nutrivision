"""NutriVision application factory."""
import logging
import os
from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException
from .config import Config
from .extensions import csrf, db, limiter


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config())
    app.config.update(overrides or {})
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is not set. Copy .env.example to .env and fill it in.")
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    db.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    from .api import api
    from .auth import auth_api, load_user
    from .pages import pages
    app.before_request(load_user)
    app.register_blueprint(auth_api, url_prefix="/api")
    app.register_blueprint(api, url_prefix="/api")
    app.register_blueprint(pages)

    from .cli import register_commands
    register_commands(app)

    @app.after_request
    def security_headers(r):
        r.headers.setdefault("X-Content-Type-Options", "nosniff")
        r.headers.setdefault("X-Frame-Options", "DENY")
        r.headers.setdefault("Referrer-Policy", "same-origin")
        r.headers.setdefault("Permissions-Policy", "camera=(self), microphone=(), geolocation=()")
        r.headers.setdefault("Content-Security-Policy",
                             "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; "
                             "media-src 'self' blob:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'")
        if request.path.startswith("/api/"):
            r.headers["Cache-Control"] = "private, no-store"
        return r

    @app.errorhandler(HTTPException)
    def http_error(e):
        messages = {404: "Not found.", 405: "That method is not allowed here.",
                    413: f"That image is too large. The limit is {app.config['MAX_CONTENT_LENGTH'] // 2**20} MB.",
                    429: "Too many attempts. Wait a minute, then try again."}
        message = messages.get(e.code, e.description)
        if request.path.startswith("/api/"):
            return jsonify(error=message), e.code
        return render_template("error.html", code=e.code, message=message), e.code

    @app.errorhandler(Exception)
    def unexpected(e):
        app.logger.exception("Unhandled error on %s", request.path)  # details go to the log, never to the user
        db.session.rollback()
        message = "Something went wrong on the server. Try again in a moment."
        if request.path.startswith("/api/"):
            return jsonify(error=message), 500
        return render_template("error.html", code=500, message=message), 500

    return app
