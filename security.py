"""Security helpers: CSRF protection, access control, rate limiting, HTTP headers."""
import hmac
import secrets
import time
from collections import defaultdict, deque
from functools import wraps

from flask import abort, flash, g, jsonify, redirect, request, session, url_for

import models
from constants import ROLE_TEACHER


# --------------------------------------------------------------------------- CSRF
def csrf_token():
    """Return the CSRF token of the session (created on first use)."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)
    return session["csrf_token"]


def is_fetch_request():
    return request.headers.get("X-Requested-With") == "fetch"


def init_security(app):
    """Register CSRF check, current-user loading and security headers."""
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def load_current_user():
        user_id = session.get("user_id")
        g.user = models.get_user(user_id) if user_id else None
        if user_id and g.user is None:
            session.clear()  # the account no longer exists

    @app.before_request
    def check_csrf():
        # Every request that changes data must carry the secret token of the session.
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
            expected = session.get("csrf_token", "")
            if not expected or not hmac.compare_digest(sent, expected):
                abort(400, "Token CSRF mancante o non valido.")

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        # No inline script, no external resource: everything comes from our own server.
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; object-src 'self'; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        )
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response


# ------------------------------------------------------------------ access control
def safe_next_url(target):
    """Accept only local paths as redirect target (prevents open redirects)."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return None


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            if is_fetch_request():
                return jsonify(error="Accedi per continuare."), 401
            flash("Accedi per continuare.", "info")
            target = request.full_path.rstrip("?") if request.method == "GET" else None
            return redirect(url_for("auth.login", next=target))
        return view(*args, **kwargs)

    return wrapped


def teacher_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != ROLE_TEACHER:
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def is_teacher():
    return g.user is not None and g.user["role"] == ROLE_TEACHER


# ------------------------------------------------------------------- rate limiting
class RateLimiter:
    """Keep the last `max_hits` events per key inside a sliding time window."""

    def __init__(self, max_hits, window_seconds):
        self.max_hits = max_hits
        self.window = window_seconds
        self._hits = defaultdict(deque)

    def _prune(self, key):
        limit = time.monotonic() - self.window
        hits = self._hits[key]
        while hits and hits[0] < limit:
            hits.popleft()
        return hits

    def blocked(self, key):
        return len(self._prune(key)) >= self.max_hits

    def hit(self, key):
        self._prune(key).append(time.monotonic())

    def clear(self, key):
        self._hits.pop(key, None)

    def reset(self):
        self._hits.clear()
