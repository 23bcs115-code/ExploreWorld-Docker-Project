import hmac
import os
import re
import secrets
import sqlite3
from datetime import timedelta
from functools import wraps
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

auth_bp = Blueprint("auth", __name__)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PASSWORD_PATTERN = re.compile(r"^(?=.*\d)(?=.*[a-z])(?=.*[A-Z])(?=.*[\W_]).{8,}$")


def get_database_path(app=None):
    """Return the configured SQLite database file path."""
    target_app = app or current_app
    configured = target_app.config.get("DATABASE")
    if configured:
        return configured
    return os.environ.get(
        "DATABASE_PATH",
        os.path.join(target_app.instance_path, "explore_world.db"),
    )


USERS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""


def get_db():
    """Get a request-scoped SQLite connection and ensure schema exists."""
    if "db" not in g:
        db_path = get_database_path()
        parent_dir = os.path.dirname(db_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute(USERS_TABLE_SQL)
        conn.commit()
        g.db = conn
    return g.db


def close_db(exception=None):
    """Close the request-scoped SQLite connection if open."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    """Initialize the SQLite users table."""
    db_path = get_database_path(app)
    parent_dir = os.path.dirname(db_path)
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(USERS_TABLE_SQL)
        conn.commit()


def get_csrf_token():
    """Return or generate a per-session anti-CSRF token."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def is_valid_csrf():
    """Validate submitted anti-CSRF token against the session token."""
    expected = session.get("_csrf_token")
    submitted = request.form.get("csrf_token", "")
    if not expected or not submitted:
        return False
    return hmac.compare_digest(expected, submitted)


def is_safe_next_url(target):
    """Allow redirects only to local application paths."""
    if not target:
        return False
    parsed = urlsplit(target)
    return (
        not parsed.scheme
        and not parsed.netloc
        and target.startswith("/")
        and not target.startswith("//")
        and not target.startswith("/\\")
    )


def load_logged_in_user():
    """Load the signed-in user into flask.g for the current request."""
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
        return

    db = get_db()
    user = db.execute(
        "SELECT id, full_name, email, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if user is None:
        session.pop("user_id", None)
        g.user = None
    else:
        g.user = user


def login_required(view):
    """Decorator to require an authenticated session on protected views."""
    @wraps(view)
    def wrapped_view(**kwargs):
        if g.get("user") is None:
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login", next=request.path))
        return view(**kwargs)

    return wrapped_view


def register_auth(app):
    """Initialize user database, session lifecycle hooks, and auth routes."""
    app.config.setdefault("PERMANENT_SESSION_LIFETIME", timedelta(days=7))
    init_db(app)
    app.teardown_appcontext(close_db)
    app.before_request(load_logged_in_user)

    @app.context_processor
    def inject_auth_context():
        return {
            "current_user": g.get("user"),
            "csrf_token": get_csrf_token,
        }

    app.register_blueprint(auth_bp)


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    """Handle new traveller account registration."""
    next_url = request.args.get("next") or request.form.get("next", "")

    if g.get("user") is not None:
        return redirect(url_for("main.home"))

    form_data = {"full_name": "", "email": ""}

    if request.method == "POST":
        if not is_valid_csrf():
            flash("Your session expired. Please try submitting the form again.", "error")
            return render_template("pages/signup.html", form_data=form_data, next_url=next_url), 400

        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        form_data = {"full_name": full_name, "email": email}

        if not full_name or not email or not password:
            flash("Please fill in all required fields.", "error")
            return render_template("pages/signup.html", form_data=form_data, next_url=next_url), 400

        if len(full_name) < 2 or len(full_name) > 100:
            flash("Full name must be between 2 and 100 characters.", "error")
            return render_template("pages/signup.html", form_data=form_data, next_url=next_url), 400

        if not EMAIL_PATTERN.match(email):
            flash("Please enter a valid email address.", "error")
            return render_template("pages/signup.html", form_data=form_data, next_url=next_url), 400

        if not PASSWORD_PATTERN.match(password):
            flash(
                "Password must be at least 8 characters and include uppercase, lowercase, a number, and a special character.",
                "error",
            )
            return render_template("pages/signup.html", form_data=form_data, next_url=next_url), 400

        db = get_db()
        existing = db.execute(
            "SELECT id FROM users WHERE email = ?",
            (email,),
        ).fetchone()
        if existing is not None:
            flash(
                "An account with this email address already exists. Please log in.",
                "error",
            )
            return render_template("pages/signup.html", form_data=form_data, next_url=next_url), 409

        password_hash = generate_password_hash(password)
        try:
            cursor = db.execute(
                "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
                (full_name, email, password_hash),
            )
            db.commit()
        except sqlite3.IntegrityError:
            flash(
                "An account with this email address already exists. Please log in.",
                "error",
            )
            return render_template("pages/signup.html", form_data=form_data, next_url=next_url), 409

        session.clear()
        session["user_id"] = cursor.lastrowid
        session["_csrf_token"] = secrets.token_urlsafe(32)

        flash(
            f"Welcome to Explore the World, {full_name}! Your account has been created.",
            "success",
        )
        if is_safe_next_url(next_url):
            return redirect(next_url)
        return redirect(url_for("main.home"))

    return render_template("pages/signup.html", form_data=form_data, next_url=next_url)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Handle user sign-in."""
    next_url = request.args.get("next") or request.form.get("next", "")

    if g.get("user") is not None:
        return redirect(url_for("main.home"))

    form_data = {"email": ""}

    if request.method == "POST":
        if not is_valid_csrf():
            flash("Your session expired. Please try logging in again.", "error")
            return render_template("pages/login.html", form_data=form_data, next_url=next_url), 400

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"

        form_data = {"email": email}

        if not email or not password:
            flash("Please enter both your email address and password.", "error")
            return render_template("pages/login.html", form_data=form_data, next_url=next_url), 400

        db = get_db()
        user = db.execute(
            "SELECT id, full_name, email, password_hash FROM users WHERE email = ?",
            (email,),
        ).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email address or password.", "error")
            return render_template("pages/login.html", form_data=form_data, next_url=next_url), 401

        session.clear()
        session["user_id"] = user["id"]
        session["remember_me"] = remember
        session.permanent = remember
        session["_csrf_token"] = secrets.token_urlsafe(32)

        flash(f"Welcome back, {user['full_name']}!", "success")
        if is_safe_next_url(next_url):
            return redirect(next_url)
        return redirect(url_for("main.home"))

    return render_template("pages/login.html", form_data=form_data, next_url=next_url)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Log out the current user via POST."""
    if not is_valid_csrf():
        flash("Unable to verify logout request. Please try again.", "error")
        return redirect(url_for("main.home"))

    session.clear()
    session["_csrf_token"] = secrets.token_urlsafe(32)
    flash("You have been logged out.", "success")
    return redirect(url_for("main.home"))
