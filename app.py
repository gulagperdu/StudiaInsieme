"""StudiaInsieme - application factory and entry point.

Run with:  python app.py
"""
import os
import secrets
from datetime import datetime, timedelta
from pathlib import Path

import click
from dotenv import load_dotenv
from flask import Flask, g, jsonify, render_template, request
from werkzeug.security import generate_password_hash

import db
import models
from constants import LEVELS, MAX_UPLOAD_MB, ROLE_TEACHER, SUBJECTS
from security import RateLimiter, init_security

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

PLACEHOLDER_KEYS = {"", "change-me", "cambia-questa-chiave"}

ERROR_MESSAGES = {
    400: ("Richiesta non valida", "Il modulo è scaduto o non è valido. Torna indietro e riprova."),
    403: ("Accesso negato", "Non hai il permesso di fare questa azione."),
    404: ("Pagina non trovata", "La pagina che cerchi non esiste o non è più disponibile."),
    413: ("File troppo grande", f"Il file supera il limite di {MAX_UPLOAD_MB} MB."),
    429: ("Troppi tentativi", "Hai fatto troppe richieste. Aspetta qualche minuto e riprova."),
    500: ("Errore del server", "Qualcosa è andato storto. Riprova tra poco."),
}


def create_app(test_config=None):
    app = Flask(__name__, instance_path=str(BASE_DIR / "instance"))

    secret_key = os.environ.get("SECRET_KEY", "")
    if secret_key in PLACEHOLDER_KEYS:
        # No secret in the repository: without a real key we use a temporary random one.
        secret_key = secrets.token_hex(32)
        print("ATTENZIONE: SECRET_KEY non impostata (vedi .env.example). "
              "Chiave temporanea: le sessioni si perdono al riavvio.")

    app.config.from_mapping(
        SECRET_KEY=secret_key,
        DATABASE=os.environ.get("DATABASE", str(BASE_DIR / "instance" / "studiainsieme.db")),
        UPLOAD_DIR=str(BASE_DIR / "instance" / "uploads"),
        MAX_CONTENT_LENGTH=MAX_UPLOAD_MB * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    init_security(app)

    # Login throttling: 5 failures / 5 min for a (IP, account) pair, 20 for one IP.
    app.extensions["login_limiter"] = RateLimiter(max_hits=5, window_seconds=300)
    app.extensions["login_ip_limiter"] = RateLimiter(max_hits=20, window_seconds=300)
    # Chat flood protection: 20 messages / minute / user.
    app.extensions["chat_limiter"] = RateLimiter(max_hits=20, window_seconds=60)

    from routes import auth, chat, main, moderation, notifications, sheets

    for module in (main, auth, sheets, chat, notifications, moderation):
        app.register_blueprint(module.bp)

    register_template_helpers(app)
    register_error_handlers(app)
    register_cli(app)
    return app


def register_template_helpers(app):
    # Globals are visible everywhere, also inside imported macros.
    app.jinja_env.globals.update(SUBJECTS=SUBJECTS, LEVELS=LEVELS, ROLE_TEACHER=ROLE_TEACHER)

    @app.context_processor
    def inject_unread_count():
        user = getattr(g, "user", None)
        return {"unread_count": models.unread_count(user["id"]) if user else 0}

    @app.template_filter("datefmt")
    def datefmt(value):
        try:
            return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
        except (TypeError, ValueError):
            return value or ""

    @app.template_filter("rating")
    def rating(value):
        """4.3333 -> '4,3' (Italian decimal comma)."""
        return f"{value:.1f}".replace(".", ",") if value is not None else "–"


def register_error_handlers(app):
    def handle(error):
        code = getattr(error, "code", 500)
        title, text = ERROR_MESSAGES.get(code, ERROR_MESSAGES[500])
        if request.headers.get("X-Requested-With") == "fetch":
            return jsonify(error=text), code
        return render_template("error.html", code=code, title=title, text=text), code

    for code in ERROR_MESSAGES:
        app.register_error_handler(code, handle)


def register_cli(app):
    @app.cli.command("create-professor")
    @click.option("--username", prompt=True)
    @click.option("--email", prompt=True)
    @click.option("--school", prompt=True)
    @click.password_option()
    def create_professor(username, email, school, password):
        """Create a professor account (professors cannot self-register)."""
        database = db.get_db()
        database.execute(
            "INSERT INTO users (username, email, password_hash, role, school, class_name,"
            " level, created_at) VALUES (?, ?, ?, ?, ?, '', NULL, ?)",
            (username, email, generate_password_hash(password), ROLE_TEACHER, school, models.now()),
        )
        database.commit()
        click.echo(f"Professore {username} creato.")


if __name__ == "__main__":
    create_app().run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG") == "1",  # the debugger is OFF by default (safer)
    )
