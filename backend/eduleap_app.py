from __future__ import annotations

import os
import random
import re
import secrets
import sqlite3
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from functools import wraps
from pathlib import Path
from urllib.parse import quote

import flask_cors
from flask import Flask, jsonify, redirect, request, session, url_for
try:
    from authlib.integrations.flask_client import OAuth
except ModuleNotFoundError:
    OAuth = None
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "instance" / "eduleap.db"
DB_PATH = os.environ.get("EDULEAP_DB_PATH", str(DEFAULT_DB_PATH))
DEMO_EMAIL = "alex@eduleap.com"
DEMO_PASSWORD = "demo12345"
DEFAULT_ALLOWED_ORIGINS = [
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    "http://127.0.0.1:5000",
    "http://localhost:5000",
]
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
OTP_PURPOSE_REGISTER = "register"
OTP_PURPOSE_PASSWORD_RESET = "password_reset"
OTP_TTL_MINUTES = max(3, int(os.environ.get("EDULEAP_OTP_TTL_MINUTES", "10")))
EMAIL_DELIVERY_MODE = os.environ.get("EDULEAP_EMAIL_DELIVERY_MODE", "preview").strip().lower()
SMTP_HOST = os.environ.get("SMTP_HOST", "").strip()
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USERNAME = os.environ.get("SMTP_USERNAME", "").strip()
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "").strip()
SMTP_FROM_EMAIL = os.environ.get("SMTP_FROM_EMAIL", SMTP_USERNAME).strip()
SMTP_FROM_NAME = os.environ.get("SMTP_FROM_NAME", "EduLeap").strip() or "EduLeap"
FRONTEND_URL = os.environ.get("EDULEAP_FRONTEND_URL", "").strip().rstrip("/")
SESSION_COOKIE_SAMESITE = os.environ.get("SESSION_COOKIE_SAMESITE", "Lax").strip() or "Lax"
SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").strip().lower() == "true"
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
MICROSOFT_CLIENT_ID = os.environ.get("MICROSOFT_CLIENT_ID", "").strip()
MICROSOFT_CLIENT_SECRET = os.environ.get("MICROSOFT_CLIENT_SECRET", "").strip()

COURSES = [
    (1, "UX Design Fundamentals", "Learn UX basics", "https://www.youtube.com/embed/3Yk6Jk8d0zE", "Google UX"),
    (2, "Python Mastery", "Complete Python course", "https://www.youtube.com/embed/gfDE2a7MKjA", "CodeWithHarry"),
    (3, "Advanced JavaScript", "Deep dive JS", "https://www.youtube.com/embed/ajdRvxDWH4w", "Apna College"),
    (4, "React Complete Guide", "React full course", "https://www.youtube.com/embed/bMknfKXIFA8", "Apna College"),
    (5, "Node.js & Express", "Backend dev", "https://www.youtube.com/embed/Oe421EPjeBE", "CodeWithHarry"),
    (6, "Data Science Python", "Data science basics", "https://www.youtube.com/embed/r-uOLxNrNk8", "freeCodeCamp"),
    (7, "Docker & Kubernetes", "DevOps tools", "https://www.youtube.com/embed/3c-iBn73dDE", "Nana"),
    (8, "MongoDB NoSQL", "MongoDB guide", "https://www.youtube.com/embed/ofme2o29ngU", "CodeWithHarry"),
    (9, "SQL & PostgreSQL", "SQL mastery", "https://www.youtube.com/embed/HXV3zeQKqGY", "freeCodeCamp"),
    (10, "Machine Learning", "ML basics", "https://www.youtube.com/embed/ukzFI9rgwfU", "Krish Naik"),
    (11, "AWS Cloud Practitioner", "Cloud basics", "https://www.youtube.com/embed/SOTamWNgDKc", "freeCodeCamp"),
    (12, "Git & GitHub Pro", "Version control", "https://www.youtube.com/embed/apGV9Kg7ics", "CodeWithHarry"),
    (13, "TypeScript Advanced", "TS course", "https://www.youtube.com/embed/30LWjhZzg50", "Academind"),
    (14, "Next.js 14 Fullstack", "Next.js guide", "https://www.youtube.com/embed/ZVnjOPwW4ZA", "Codevolution"),
    (15, "Cybersecurity Basics", "Security fundamentals", "https://www.youtube.com/embed/U_P23SqJaDc", "NetworkChuck"),
]

MODULES = [
    (1, 1, "UX Research", "3Yk6Jk8d0zE", "14:20"),
    (2, 1, "Wireframing", "3Yk6Jk8d0zE", "12:45"),
    (3, 1, "Prototyping", "3Yk6Jk8d0zE", "18:10"),
    (4, 2, "Python Basics", "gfDE2a7MKjA", "15:30"),
    (5, 2, "OOP", "gfDE2a7MKjA", "22:00"),
    (6, 2, "Projects", "gfDE2a7MKjA", "20:15"),
    (7, 3, "ES6", "ajdRvxDWH4w", "16:50"),
    (8, 3, "Async JS", "ajdRvxDWH4w", "19:20"),
    (9, 3, "Modules", "ajdRvxDWH4w", "13:40"),
    (10, 4, "Hooks", "bMknfKXIFA8", "21:10"),
    (11, 4, "Router", "bMknfKXIFA8", "17:35"),
    (12, 4, "Redux", "bMknfKXIFA8", "24:05"),
    (13, 5, "Express Setup", "Oe421EPjeBE", "18:45"),
    (14, 5, "Auth", "Oe421EPjeBE", "23:15"),
    (15, 5, "APIs", "Oe421EPjeBE", "20:05"),
    (16, 6, "Pandas", "r-uOLxNrNk8", "19:40"),
    (17, 6, "NumPy", "r-uOLxNrNk8", "17:25"),
    (18, 6, "ML Basics", "r-uOLxNrNk8", "21:50"),
    (19, 7, "Docker Basics", "3c-iBn73dDE", "22:10"),
    (20, 7, "Containers in Practice", "3RtaDHkQuKA", "19:35"),
    (21, 7, "Kubernetes Deployment", "X48VuDVv0Z0", "25:20"),
    (22, 8, "MongoDB Basics", "ofme2o29ngU", "18:30"),
    (23, 8, "CRUD Operations", "VzVOvI2F1SY", "22:15"),
    (24, 8, "Aggregation Pipeline", "HS_h4iCdZow", "25:45"),
    (25, 9, "SQL Fundamentals", "9Pzj7Aj25lw", "19:20"),
    (26, 9, "Advanced Joins", "BHwzDmr6d7s", "24:10"),
    (27, 9, "Optimization", "Y-_2nWLRmYA", "21:30"),
    (28, 10, "ML Foundations", "ukzFI9rgwfU", "17:45"),
    (29, 10, "Regression", "4qVRBYAdVSo", "26:30"),
    (30, 10, "Neural Networks", "ILGXo8-ZG30", "28:40"),
    (31, 11, "AWS Core Services", "SOTamCETW8w", "20:15"),
    (32, 11, "IAM Essentials", "F1sX69OOLfI", "22:45"),
    (33, 11, "Cost Optimization", "bSWnZIzRdDc", "19:20"),
    (34, 12, "Git Fundamentals", "RGOj5yH7evk", "16:50"),
    (35, 12, "Branching", "w3jLJU7DT5W", "20:30"),
    (36, 12, "GitHub Collaboration", "LrdJiKGxtsM", "23:15"),
    (37, 13, "Type System", "1TW9T5GCZOE", "19:45"),
    (38, 13, "Generics", "yLT0aUnvmXU", "22:10"),
    (39, 13, "Advanced Patterns", "nZPLuXvNHTc", "25:15"),
    (40, 14, "Next.js Fundamentals", "J1JqbJL9KgI", "21:30"),
    (41, 14, "App Router", "0TLngF5rZ60", "26:20"),
    (42, 14, "Deployment", "4j7qDJLnqQw", "22:15"),
    (43, 15, "Intro to Security", "86cQJ0MMmrc", "16:20"),
    (44, 15, "Threat Prevention", "hxrHfjxwBW8", "23:15"),
    (45, 15, "Encryption", "HEb2-NKCUOA", "19:40"),
]

app = Flask(__name__, static_folder=str(BASE_DIR / "static"))
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "eduleap-dev-secret")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = SESSION_COOKIE_SAMESITE
app.config["SESSION_COOKIE_SECURE"] = SESSION_COOKIE_SECURE
cors_origins = os.environ.get("CORS_ALLOWED_ORIGINS")
allowed_origins = (
    [origin.strip() for origin in cors_origins.split(",") if origin.strip()]
    if cors_origins
    else DEFAULT_ALLOWED_ORIGINS
)
if FRONTEND_URL and FRONTEND_URL not in allowed_origins:
    allowed_origins.append(FRONTEND_URL)
flask_cors.CORS(app, supports_credentials=True, origins=allowed_origins)
oauth = OAuth(app) if OAuth else None
oauth_clients: dict[str, dict] = {}


def get_db_connection() -> sqlite3.Connection:
    db_path = Path(DB_PATH.replace("file:", "", 1)) if not DB_PATH.startswith("file:") else None
    if db_path:
        db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, uri=DB_PATH.startswith("file:"))
    connection.row_factory = sqlite3.Row
    return connection


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def ensure_column(cursor: sqlite3.Cursor, table: str, column: str, definition: str) -> None:
    existing_columns = {row[1] for row in cursor.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in existing_columns:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def serialize_user(row: sqlite3.Row | None) -> dict | None:
    if not row:
        return None
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "points": row["points"],
        "email_verified": bool(row["email_verified"]) if "email_verified" in row.keys() else False,
        "auth_provider": row["auth_provider"] if "auth_provider" in row.keys() else "password",
    }


def get_frontend_url() -> str:
    if FRONTEND_URL:
        return FRONTEND_URL
    return request.host_url.rstrip("/")


def is_valid_email(email: str) -> bool:
    return bool(EMAIL_REGEX.match(email))


def json_error(message: str, status_code: int, extra: dict | None = None) -> tuple:
    payload = {"error": message}
    if extra:
        payload.update(extra)
    return jsonify(payload), status_code


def duration_to_minutes(value: str | None) -> float:
    if not value:
        return 0.0
    parts = str(value).split(":")
    try:
        numbers = [int(part) for part in parts]
    except ValueError:
        return 0.0
    if len(numbers) == 2:
        minutes, seconds = numbers
        return minutes + (seconds / 60)
    if len(numbers) == 3:
        hours, minutes, seconds = numbers
        return (hours * 60) + minutes + (seconds / 60)
    return 0.0


def get_current_user() -> sqlite3.Row | None:
    user_id = session.get("user_id")
    if not user_id:
        return None

    connection = get_db_connection()
    row = connection.execute(
        "SELECT id, name, email, points, email_verified, auth_provider FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    connection.close()
    return row


def generate_captcha_payload() -> dict:
    operator = random.choice(["+", "-"])
    left = random.randint(2, 9)
    right = random.randint(1, 9)
    if operator == "-" and right > left:
        left, right = right, left

    answer = left + right if operator == "+" else left - right
    token = secrets.token_hex(8)
    session["auth_captcha"] = {"token": token, "answer": str(answer)}
    return {
        "token": token,
        "prompt": f"What is {left} {operator} {right}?"
    }


def verify_captcha(data: dict) -> tuple[bool, dict]:
    stored = session.get("auth_captcha")
    provided_answer = str((data.get("captcha_answer") or "")).strip()
    provided_token = (data.get("captcha_token") or "").strip()

    if stored and provided_token == stored.get("token") and provided_answer == stored.get("answer"):
        session.pop("auth_captcha", None)
        return True, {}

    session.pop("auth_captcha", None)
    return False, {
        "error": "Captcha verification failed",
        "captcha": generate_captcha_payload(),
    }


def is_smtp_configured() -> bool:
    return bool(SMTP_HOST and SMTP_FROM_EMAIL and ((SMTP_USERNAME and SMTP_PASSWORD) or EMAIL_DELIVERY_MODE == "smtp-open"))


def email_delivery_available() -> bool:
    return is_smtp_configured() or EMAIL_DELIVERY_MODE == "preview"


def send_otp_email(email: str, code: str, purpose: str) -> dict:
    purpose_title = "email verification" if purpose == OTP_PURPOSE_REGISTER else "password reset"
    subject = f"Your EduLeap {purpose_title} code"
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = f"{SMTP_FROM_NAME} <{SMTP_FROM_EMAIL or 'no-reply@eduleap.local'}>"
    message["To"] = email
    message.set_content(
        f"Your EduLeap {purpose_title} code is {code}. It expires in {OTP_TTL_MINUTES} minutes."
    )

    if is_smtp_configured():
        smtp_factory = smtplib.SMTP_SSL if SMTP_PORT == 465 else smtplib.SMTP
        with smtp_factory(SMTP_HOST, SMTP_PORT, timeout=20) as smtp:
            smtp.ehlo()
            if SMTP_PORT != 465:
                smtp.starttls()
                smtp.ehlo()
            if SMTP_USERNAME and SMTP_PASSWORD:
                smtp.login(SMTP_USERNAME, SMTP_PASSWORD)
            smtp.send_message(message)
        return {"delivery": "email"}

    if EMAIL_DELIVERY_MODE == "preview":
        return {"delivery": "preview", "otp_preview": code}

    raise RuntimeError("OTP email delivery is not configured")


def create_email_otp(
    connection: sqlite3.Connection,
    email: str,
    purpose: str,
    *,
    name: str = "",
    password_hash: str = "",
) -> dict:
    code = f"{random.randint(0, 999999):06d}"
    expires_at = to_iso(utc_now() + timedelta(minutes=OTP_TTL_MINUTES))
    delivery = send_otp_email(email, code, purpose)
    connection.execute(
        "DELETE FROM email_otps WHERE lower(email) = ? AND purpose = ?",
        (email.lower(), purpose),
    )
    connection.execute(
        """
        INSERT INTO email_otps (email, purpose, code_hash, expires_at, meta_name, meta_password_hash, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (email.lower(), purpose, generate_password_hash(code), expires_at, name, password_hash, to_iso(utc_now())),
    )
    connection.commit()
    return delivery


def consume_email_otp(connection: sqlite3.Connection, email: str, purpose: str, code: str) -> tuple[sqlite3.Row | None, str | None]:
    row = connection.execute(
        """
        SELECT id, email, purpose, code_hash, expires_at, meta_name, meta_password_hash
        FROM email_otps
        WHERE lower(email) = ? AND purpose = ? AND consumed_at IS NULL
        ORDER BY created_at DESC, id DESC
        LIMIT 1
        """,
        (email.lower(), purpose),
    ).fetchone()

    if not row:
        return None, "Request a fresh OTP first"

    expires_at = parse_iso(row["expires_at"])
    if not expires_at or expires_at < utc_now():
        connection.execute("DELETE FROM email_otps WHERE id = ?", (row["id"],))
        connection.commit()
        return None, "OTP expired. Request a new one"

    if not check_password_hash(row["code_hash"], code):
        return None, "Invalid OTP"

    connection.execute("UPDATE email_otps SET consumed_at = ? WHERE id = ?", (to_iso(utc_now()), row["id"]))
    connection.commit()
    return row, None


def get_oauth_callback_url(provider: str) -> str:
    return url_for("oauth_callback", provider=provider, _external=True)


def get_public_auth_providers() -> list[dict]:
    providers = []
    for provider in oauth_clients.values():
        providers.append(
            {
                "id": provider["id"],
                "label": provider["label"],
                "url": provider["authorize_url"],
            }
        )
    return providers


def configure_oauth_provider(
    provider_id: str,
    label: str,
    *,
    client_id: str,
    client_secret: str,
    server_metadata_url: str,
    scope: str,
) -> None:
    if not oauth or not client_id or not client_secret:
        return

    oauth.register(
        provider_id,
        client_id=client_id,
        client_secret=client_secret,
        server_metadata_url=server_metadata_url,
        client_kwargs={"scope": scope},
    )
    oauth_clients[provider_id] = {
        "id": provider_id,
        "label": label,
        "authorize_url": f"/api/auth/oauth/{provider_id}",
    }


def build_social_profile(provider: str, claims: dict) -> tuple[str, str, str]:
    if provider == "google":
        email = (claims.get("email") or "").strip().lower()
        name = (claims.get("name") or claims.get("given_name") or email.split("@")[0]).strip()
        subject = claims.get("sub") or email
        email_verified = claims.get("email_verified", False)
    else:
        email = (claims.get("email") or claims.get("preferred_username") or "").strip().lower()
        name = (claims.get("name") or claims.get("given_name") or email.split("@")[0]).strip()
        subject = claims.get("sub") or claims.get("oid") or email
        email_verified = bool(email)

    if not email:
        raise ValueError("This provider did not return an email address.")
    if not email_verified:
        raise ValueError("This provider did not return a verified email address.")
    return email, name or email.split("@")[0], str(subject)


def upsert_oauth_user(provider: str, claims: dict) -> sqlite3.Row:
    email, name, subject = build_social_profile(provider, claims)
    connection = get_db_connection()
    existing = connection.execute(
        """
        SELECT id, name, email, points, email_verified, auth_provider
        FROM users
        WHERE lower(email) = ?
        """,
        (email,),
    ).fetchone()

    if existing:
        connection.execute(
            """
            UPDATE users
            SET email_verified = 1,
                auth_provider = CASE
                    WHEN auth_provider = 'password' THEN auth_provider
                    ELSE ?
                END,
                oauth_provider = ?,
                oauth_subject = ?,
                name = COALESCE(NULLIF(name, ''), ?)
            WHERE id = ?
            """,
            (provider, provider, subject, name, existing["id"]),
        )
        connection.commit()
        row = connection.execute(
            "SELECT id, name, email, points, email_verified, auth_provider FROM users WHERE id = ?",
            (existing["id"],),
        ).fetchone()
        connection.close()
        return row

    cursor = connection.cursor()
    cursor.execute(
        """
        INSERT INTO users (name, email, password_hash, points, created_at, email_verified, auth_provider, oauth_provider, oauth_subject)
        VALUES (?, ?, NULL, 0, CURRENT_TIMESTAMP, 1, ?, ?, ?)
        """,
        (name, email, provider, provider, subject),
    )
    user_id = cursor.lastrowid
    connection.commit()
    row = connection.execute(
        "SELECT id, name, email, points, email_verified, auth_provider FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    connection.close()
    return row


configure_oauth_provider(
    "google",
    "Continue with Google",
    client_id=GOOGLE_CLIENT_ID,
    client_secret=GOOGLE_CLIENT_SECRET,
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    scope="openid email profile",
)
configure_oauth_provider(
    "microsoft",
    "Continue with Microsoft",
    client_id=MICROSOFT_CLIENT_ID,
    client_secret=MICROSOFT_CLIENT_SECRET,
    server_metadata_url="https://login.microsoftonline.com/common/v2.0/.well-known/openid-configuration",
    scope="openid email profile",
)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required"}), 401
        return view(user, *args, **kwargs)

    return wrapped


def seed_courses(cursor: sqlite3.Cursor) -> None:
    cursor.executemany(
        """
        INSERT OR IGNORE INTO courses (id, name, description, video_url, instructor)
        VALUES (?, ?, ?, ?, ?)
        """,
        COURSES,
    )
    cursor.executemany(
        """
        INSERT OR IGNORE INTO modules (id, course_id, name, video_id, duration, completed)
        VALUES (?, ?, ?, ?, ?, 0)
        """,
        MODULES,
    )


def init_db() -> None:
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            points INTEGER DEFAULT 0
        )
        """
    )
    ensure_column(cursor, "users", "password_hash", "TEXT")
    ensure_column(cursor, "users", "created_at", "TEXT")
    ensure_column(cursor, "users", "email_verified", "INTEGER DEFAULT 0")
    ensure_column(cursor, "users", "auth_provider", "TEXT DEFAULT 'password'")
    ensure_column(cursor, "users", "oauth_provider", "TEXT")
    ensure_column(cursor, "users", "oauth_subject", "TEXT")

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            video_url TEXT,
            instructor TEXT
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS modules (
            id INTEGER PRIMARY KEY,
            course_id INTEGER,
            name TEXT,
            video_id TEXT,
            duration TEXT,
            completed BOOLEAN DEFAULT 0,
            FOREIGN KEY (course_id) REFERENCES courses (id)
        )
        """
    )
    ensure_column(cursor, "modules", "video_id", "TEXT")
    ensure_column(cursor, "modules", "duration", "TEXT")

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS user_module_progress (
            user_id INTEGER NOT NULL,
            module_id INTEGER NOT NULL,
            completed_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, module_id),
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (module_id) REFERENCES modules (id)
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS user_course_completions (
            user_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            completed_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, course_id),
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (course_id) REFERENCES courses (id)
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS email_otps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            purpose TEXT NOT NULL,
            code_hash TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            consumed_at TEXT,
            meta_name TEXT,
            meta_password_hash TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    seed_courses(cursor)

    demo_hash = generate_password_hash(DEMO_PASSWORD)
    cursor.execute(
        """
        INSERT OR IGNORE INTO users (id, name, email, password_hash, points, created_at, email_verified, auth_provider)
        VALUES (1, 'Alex Dev', ?, ?, 2450, CURRENT_TIMESTAMP, 1, 'password')
        """,
        (DEMO_EMAIL, demo_hash),
    )
    cursor.execute(
        """
        UPDATE users
        SET password_hash = COALESCE(password_hash, ?),
            created_at = COALESCE(created_at, CURRENT_TIMESTAMP),
            email_verified = COALESCE(email_verified, 1),
            auth_provider = COALESCE(auth_provider, 'password')
        WHERE id = 1
        """,
        (demo_hash,),
    )
    cursor.execute("UPDATE users SET auth_provider = COALESCE(auth_provider, 'password')")
    cursor.execute("UPDATE users SET email_verified = 1 WHERE email_verified IS NULL")
    cursor.execute("UPDATE users SET email_verified = 1 WHERE password_hash IS NOT NULL AND created_at IS NOT NULL AND email_verified = 0")

    connection.commit()
    connection.close()


@app.get("/")
def home():
    return app.send_static_file("index.html")


@app.get("/health")
def health():
    try:
        connection = get_db_connection()
        connection.execute("SELECT 1").fetchone()
        connection.close()
        return jsonify({"status": "ok", "database": "ok"})
    except Exception as exc:
        return jsonify({"status": "error", "database": str(exc)}), 500


@app.get("/api/auth/session")
def auth_session():
    user = get_current_user()
    return jsonify({"authenticated": bool(user), "user": serialize_user(user)})


@app.get("/api/auth/providers")
def auth_providers():
    delivery_mode = "smtp" if is_smtp_configured() else EMAIL_DELIVERY_MODE
    return jsonify(
        {
            "providers": get_public_auth_providers(),
            "email_delivery_mode": delivery_mode,
            "email_otp_enabled": email_delivery_available(),
        }
    )


@app.get("/api/auth/captcha")
def auth_captcha():
    return jsonify(generate_captcha_payload())


def validate_auth_payload(name: str, email: str, password: str) -> tuple[bool, tuple | None]:
    if len(name) < 2:
        return False, json_error("Name must be at least 2 characters", 400, {"captcha": generate_captcha_payload()})
    if not is_valid_email(email):
        return False, json_error("Enter a valid email", 400, {"captcha": generate_captcha_payload()})
    if len(password) < 6:
        return False, json_error("Password must be at least 6 characters", 400, {"captcha": generate_captcha_payload()})
    return True, None


@app.post("/api/auth/register/start")
def register_start():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    captcha_valid, captcha_error = verify_captcha(data)
    if not captcha_valid:
        return jsonify(captcha_error), 400

    valid, error_response = validate_auth_payload(name, email, password)
    if not valid:
        return error_response

    if not email_delivery_available():
        return json_error(
            "OTP email delivery is not configured on the server yet",
            503,
            {"captcha": generate_captcha_payload()},
        )

    connection = get_db_connection()
    existing = connection.execute(
        "SELECT id FROM users WHERE lower(email) = ?",
        (email,),
    ).fetchone()
    if existing:
        connection.close()
        return json_error("An account with this email already exists", 409, {"captcha": generate_captcha_payload()})

    try:
        delivery = create_email_otp(
            connection,
            email,
            OTP_PURPOSE_REGISTER,
            name=name,
            password_hash=generate_password_hash(password),
        )
    except RuntimeError as exc:
        connection.close()
        return json_error(str(exc), 503, {"captcha": generate_captcha_payload()})
    connection.close()

    message = "Verification code sent to your email."
    if delivery["delivery"] == "preview":
        message = "Preview OTP generated because SMTP is not configured."
    return jsonify({"message": message, **delivery, "captcha": generate_captcha_payload()})


@app.post("/api/auth/register/verify")
def register_verify():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    otp_code = (data.get("otp_code") or "").strip()

    if not is_valid_email(email):
        return json_error("Enter a valid email", 400, {"captcha": generate_captcha_payload()})
    if len(otp_code) < 4:
        return json_error("Enter the OTP sent to your email", 400, {"captcha": generate_captcha_payload()})

    connection = get_db_connection()
    existing = connection.execute(
        "SELECT id FROM users WHERE lower(email) = ?",
        (email,),
    ).fetchone()
    if existing:
        connection.close()
        return json_error("An account with this email already exists", 409, {"captcha": generate_captcha_payload()})

    otp_row, otp_error = consume_email_otp(connection, email, OTP_PURPOSE_REGISTER, otp_code)
    if otp_error or not otp_row:
        connection.close()
        return json_error(otp_error or "Invalid OTP", 400, {"captcha": generate_captcha_payload()})

    cursor = connection.cursor()
    cursor.execute(
        """
        INSERT INTO users (name, email, password_hash, points, created_at, email_verified, auth_provider)
        VALUES (?, ?, ?, 0, CURRENT_TIMESTAMP, 1, 'password')
        """,
        (otp_row["meta_name"] or email.split("@")[0], email, otp_row["meta_password_hash"]),
    )
    user_id = cursor.lastrowid
    connection.commit()
    row = connection.execute(
        "SELECT id, name, email, points, email_verified, auth_provider FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    connection.close()

    session["user_id"] = user_id
    return jsonify({"message": "Email verified successfully", "user": serialize_user(row)}), 201


@app.post("/api/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    if (data.get("otp_code") or "").strip():
        return register_verify()
    return register_start()


@app.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    captcha_valid, captcha_error = verify_captcha(data)
    if not captcha_valid:
        return jsonify(captcha_error), 400

    connection = get_db_connection()
    row = connection.execute(
        """
        SELECT id, name, email, points, password_hash, email_verified, auth_provider
        FROM users
        WHERE lower(email) = ?
        """,
        (email,),
    ).fetchone()
    connection.close()

    if not row:
        return json_error("Invalid email or password", 401, {"captcha": generate_captcha_payload()})
    if not row["email_verified"]:
        return json_error("Verify your email with OTP before logging in", 403, {"captcha": generate_captcha_payload()})
    if not row["password_hash"]:
        provider_name = row["auth_provider"].title() if row["auth_provider"] else "social"
        return json_error(f"Use {provider_name} sign-in for this account", 401, {"captcha": generate_captcha_payload()})
    if not check_password_hash(row["password_hash"], password):
        return json_error("Invalid email or password", 401, {"captcha": generate_captcha_payload()})

    session["user_id"] = row["id"]
    return jsonify({"user": serialize_user(row)})


@app.post("/api/auth/password-reset/start")
def password_reset_start():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    captcha_valid, captcha_error = verify_captcha(data)
    if not captcha_valid:
        return jsonify(captcha_error), 400

    if not is_valid_email(email):
        return json_error("Enter a valid email", 400, {"captcha": generate_captcha_payload()})
    if len(password) < 6:
        return json_error("Password must be at least 6 characters", 400, {"captcha": generate_captcha_payload()})

    connection = get_db_connection()
    row = connection.execute(
        """
        SELECT id
        FROM users
        WHERE lower(email) = ?
        """,
        (email,),
    ).fetchone()

    if not row:
        connection.close()
        return json_error("No account found for this email", 404, {"captcha": generate_captcha_payload()})

    try:
        delivery = create_email_otp(
            connection,
            email,
            OTP_PURPOSE_PASSWORD_RESET,
            password_hash=generate_password_hash(password),
        )
    except RuntimeError as exc:
        connection.close()
        return json_error(str(exc), 503, {"captcha": generate_captcha_payload()})
    connection.close()

    message = "Password reset code sent to your email."
    if delivery["delivery"] == "preview":
        message = "Preview reset OTP generated because SMTP is not configured."
    return jsonify({"message": message, **delivery, "captcha": generate_captcha_payload()})


@app.post("/api/auth/password-reset/verify")
def password_reset_verify():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    otp_code = (data.get("otp_code") or "").strip()

    if not is_valid_email(email):
        return json_error("Enter a valid email", 400, {"captcha": generate_captcha_payload()})
    if len(otp_code) < 4:
        return json_error("Enter the OTP sent to your email", 400, {"captcha": generate_captcha_payload()})

    connection = get_db_connection()
    row = connection.execute(
        "SELECT id FROM users WHERE lower(email) = ?",
        (email,),
    ).fetchone()
    if not row:
        connection.close()
        return json_error("No account found for this email", 404, {"captcha": generate_captcha_payload()})

    otp_row, otp_error = consume_email_otp(connection, email, OTP_PURPOSE_PASSWORD_RESET, otp_code)
    if otp_error or not otp_row:
        connection.close()
        return json_error(otp_error or "Invalid OTP", 400, {"captcha": generate_captcha_payload()})

    connection.execute(
        """
        UPDATE users
        SET password_hash = ?, email_verified = 1, auth_provider = COALESCE(auth_provider, 'password')
        WHERE id = ?
        """,
        (otp_row["meta_password_hash"], row["id"]),
    )
    connection.commit()
    updated_row = connection.execute(
        "SELECT id, name, email, points, email_verified, auth_provider FROM users WHERE id = ?",
        (row["id"],),
    ).fetchone()
    connection.close()

    session["user_id"] = row["id"]
    return jsonify({"message": "Password updated", "user": serialize_user(updated_row)})


@app.post("/api/auth/reset-password")
def reset_password():
    data = request.get_json(silent=True) or {}
    if (data.get("otp_code") or "").strip():
        return password_reset_verify()
    return password_reset_start()


@app.get("/api/auth/oauth/<provider>")
def oauth_authorize(provider: str):
    client = oauth.create_client(provider) if oauth else None
    if not client:
        return redirect(f"{get_frontend_url()}?auth_error={quote('This sign-in provider is not configured yet')}")

    return client.authorize_redirect(get_oauth_callback_url(provider))


@app.get("/api/auth/oauth/<provider>/callback")
def oauth_callback(provider: str):
    client = oauth.create_client(provider) if oauth else None
    if not client:
        return redirect(f"{get_frontend_url()}?auth_error={quote('This sign-in provider is not configured yet')}")

    try:
        token = client.authorize_access_token()
        claims = token.get("userinfo")
        if not claims:
            claims = client.userinfo(token=token)
        user = upsert_oauth_user(provider, claims)
        session["user_id"] = user["id"]
        return redirect(f"{get_frontend_url()}?auth_success={quote(provider)}")
    except Exception as exc:
        return redirect(f"{get_frontend_url()}?auth_error={quote(str(exc))}")


@app.post("/api/auth/logout")
def auth_logout():
    session.clear()
    return jsonify({"success": True})


@app.get("/api/user")
@login_required
def get_user(user):
    return jsonify(serialize_user(user))


@app.patch("/api/user/profile")
@login_required
def update_profile(user):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()

    if len(name) < 2:
        return jsonify({"error": "Name must be at least 2 characters"}), 400

    connection = get_db_connection()
    connection.execute("UPDATE users SET name = ? WHERE id = ?", (name, user["id"]))
    connection.commit()
    updated = connection.execute(
        "SELECT id, name, email, points, email_verified, auth_provider FROM users WHERE id = ?",
        (user["id"],),
    ).fetchone()
    connection.close()
    return jsonify(serialize_user(updated))


@app.get("/api/stats")
@login_required
def get_stats(user):
    connection = get_db_connection()
    completed_modules = connection.execute(
        "SELECT COUNT(*) AS total FROM user_module_progress WHERE user_id = ?",
        (user["id"],),
    ).fetchone()["total"]
    completed_courses = connection.execute(
        "SELECT COUNT(*) AS total FROM user_course_completions WHERE user_id = ?",
        (user["id"],),
    ).fetchone()["total"]
    total_courses = connection.execute("SELECT COUNT(*) AS total FROM courses").fetchone()["total"]
    watched_rows = connection.execute(
        """
        SELECT m.duration
        FROM user_module_progress ump
        JOIN modules m ON m.id = ump.module_id
        WHERE ump.user_id = ?
        """,
        (user["id"],),
    ).fetchall()
    total_modules = connection.execute("SELECT COUNT(*) AS total FROM modules").fetchone()["total"]
    connection.close()
    watched_minutes = sum(duration_to_minutes(row["duration"]) for row in watched_rows)
    hours_week = round(watched_minutes / 60, 1)
    completion_rate = round((completed_modules / total_modules) * 100) if total_modules else 0
    return jsonify(
        {
            "hours_today": round(min(watched_minutes / 60, 8), 1),
            "hours_week": hours_week,
            "completed_modules": completed_modules,
            "completed_courses": completed_courses,
            "total_courses": total_courses,
            "total_modules": total_modules,
            "completion_rate": completion_rate,
            "certificates": completed_courses,
            "watched_minutes": round(watched_minutes),
        }
    )


@app.get("/api/courses")
@login_required
def get_courses(user):
    connection = get_db_connection()
    rows = connection.execute(
        "SELECT id, name, description FROM courses ORDER BY id"
    ).fetchall()
    connection.close()
    return jsonify([{"name": row["name"], "desc": row["description"]} for row in rows])


@app.get("/api/course/<name>")
@login_required
def get_course(user, name):
    connection = get_db_connection()
    row = connection.execute(
        "SELECT video_url FROM courses WHERE name = ?",
        (name,),
    ).fetchone()
    connection.close()
    return jsonify({"video_url": row["video_url"] if row else ""})


@app.get("/api/course/<name>/modules")
@login_required
def get_modules(user, name):
    connection = get_db_connection()
    rows = connection.execute(
        """
        SELECT m.name, m.video_id, m.duration,
               CASE WHEN ump.user_id IS NULL THEN 0 ELSE 1 END AS completed
        FROM modules m
        JOIN courses c ON c.id = m.course_id
        LEFT JOIN user_module_progress ump
            ON ump.module_id = m.id AND ump.user_id = ?
        WHERE c.name = ?
        ORDER BY m.id
        """,
        (user["id"], name),
    ).fetchall()
    connection.close()
    return jsonify(
        [
            {
                "title": row["name"],
                "id": row["video_id"],
                "duration": row["duration"] or "",
                "completed": bool(row["completed"]),
            }
            for row in rows
        ]
    )


@app.get("/api/progress")
@login_required
def get_progress(user):
    connection = get_db_connection()
    rows = connection.execute(
        """
        SELECT c.name,
               SUM(CASE WHEN ump.user_id IS NULL THEN 0 ELSE 1 END) AS watched,
               COUNT(m.id) AS total,
               CASE WHEN ucc.user_id IS NULL THEN 0 ELSE 1 END AS completed_course
        FROM courses c
        LEFT JOIN modules m ON m.course_id = c.id
        LEFT JOIN user_module_progress ump
            ON ump.module_id = m.id AND ump.user_id = ?
        LEFT JOIN user_course_completions ucc
            ON ucc.course_id = c.id AND ucc.user_id = ?
        GROUP BY c.id, c.name
        HAVING COUNT(m.id) > 0
        ORDER BY c.id
        """,
        (user["id"], user["id"]),
    ).fetchall()
    connection.close()
    return jsonify(
        [
            {
                "name": row["name"],
                "watched": row["watched"],
                "total": row["total"],
                "completed_course": bool(row["completed_course"]),
            }
            for row in rows
        ]
    )


@app.post("/api/complete-video")
@login_required
def complete_video(user):
    data = request.get_json(silent=True) or {}
    course_name = data.get("course_name")
    video_name = data.get("video_name")
    if not course_name or not video_name:
        return jsonify({"error": "course_name and video_name are required"}), 400

    connection = get_db_connection()
    cursor = connection.cursor()
    module_row = cursor.execute(
        """
        SELECT m.id
        FROM modules m
        JOIN courses c ON c.id = m.course_id
        WHERE c.name = ? AND m.name = ?
        """,
        (course_name, video_name),
    ).fetchone()
    if not module_row:
        connection.close()
        return jsonify({"error": "Module not found"}), 404

    cursor.execute(
        """
        INSERT OR IGNORE INTO user_module_progress (user_id, module_id, completed_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
        """,
        (user["id"], module_row["id"]),
    )
    if cursor.rowcount:
        cursor.execute("UPDATE users SET points = points + 50 WHERE id = ?", (user["id"],))
    points = cursor.execute("SELECT points FROM users WHERE id = ?", (user["id"],)).fetchone()["points"]
    connection.commit()
    connection.close()
    return jsonify({"points": points, "awarded": bool(cursor.rowcount)})


@app.post("/api/complete-course")
@login_required
def complete_course(user):
    data = request.get_json(silent=True) or {}
    course_name = data.get("course_name")
    if not course_name:
        return jsonify({"error": "course_name is required"}), 400

    connection = get_db_connection()
    cursor = connection.cursor()
    course_row = cursor.execute(
        "SELECT id FROM courses WHERE name = ?",
        (course_name,),
    ).fetchone()
    if not course_row:
        connection.close()
        return jsonify({"error": "Course not found"}), 404

    cursor.execute(
        """
        INSERT OR IGNORE INTO user_course_completions (user_id, course_id, completed_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
        """,
        (user["id"], course_row["id"]),
    )
    if cursor.rowcount:
        cursor.execute("UPDATE users SET points = points + 500 WHERE id = ?", (user["id"],))
    points = cursor.execute("SELECT points FROM users WHERE id = ?", (user["id"],)).fetchone()["points"]
    connection.commit()
    connection.close()
    return jsonify({"points": points, "awarded": bool(cursor.rowcount)})


init_db()


if __name__ == "__main__":
    print("Backend running at http://localhost:5000")
    print(f"Demo login: {DEMO_EMAIL} / {DEMO_PASSWORD}")
    app.run(debug=True)
