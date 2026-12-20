"""Catatan Tim: aplikasi notes multi-tenant untuk PaaS Kelompok 1.

Aturan yang dijaga di file ini:
- customer_id selalu diambil dari user yang login, tidak pernah dari URL atau form.
- Tidak ada data atau sesi yang disimpan di replika: data di Postgres, sesi di cookie.
- "/" dan "/health" tetap menjawab 200 walau database mati.
"""

import hmac
import logging
import os
import re
import secrets
import socket
import sys
import threading
from collections import Counter
from datetime import timedelta, timezone

import psycopg
from flask import (
    Flask,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from werkzeug.security import check_password_hash, generate_password_hash

DATABASE_URL = os.environ.get("DATABASE_URL", "")
USAGE_TOKEN = os.environ.get("USAGE_TOKEN", "")
VERSION = os.environ.get("APP_VERSION", "dev")
REPLICA = os.environ.get("REPLICA_NAME") or socket.gethostname()

FLUSH_SECONDS = 5
ANONYMOUS = "_anonim"  # request tanpa login; nama customer tidak pernah diawali "_"
# client_encoding eksplisit: tanpa ini, database ber-encoding SQL_ASCII mengembalikan bytes.
CONNECT_OPTIONS = {"connect_timeout": 3, "client_encoding": "utf8"}
HASH_METHOD = "pbkdf2:sha256:600000"  # hemat memori, penting karena replika hanya 400 MB
MAX_TITLE, MAX_BODY, MAX_NAME, MAX_LIST = 200, 10_000, 80, 200

WIB = timezone(timedelta(hours=7))

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    slug       TEXT NOT NULL UNIQUE,
    name       TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS users (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id   BIGINT NOT NULL REFERENCES customers (id) ON DELETE CASCADE,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS notes (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id BIGINT NOT NULL REFERENCES customers (id) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    body        TEXT NOT NULL DEFAULT '',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS notes_customer_idx ON notes (customer_id, id DESC);
CREATE TABLE IF NOT EXISTS usage (
    customer TEXT PRIMARY KEY,
    requests BIGINT NOT NULL DEFAULT 0
);
"""

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or None,
    SESSION_COOKIE_NAME="catatan",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=128 * 1024,
)

log = logging.getLogger("catatan")
log.setLevel(logging.INFO)
if not log.handlers:
    _handler = logging.StreamHandler(sys.stdout)
    _handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    log.addHandler(_handler)

# ---------------------------------------------------------------- database

_pool = None
_pool_lock = threading.Lock()


def pool():
    """Koneksi dibuat saat pertama dipakai, jadi aplikasi bisa start tanpa database."""
    global _pool
    if _pool is None:
        with _pool_lock:
            if _pool is None:
                # Beberapa replika bisa start bersamaan; advisory lock mencegah
                # dua replika membuat tabel pada saat yang sama.
                with psycopg.connect(DATABASE_URL, **CONNECT_OPTIONS) as conn:
                    conn.execute("SELECT pg_advisory_xact_lock(471001)")
                    conn.execute(SCHEMA)
                _pool = ConnectionPool(
                    DATABASE_URL,
                    min_size=0,
                    max_size=4,
                    timeout=5,
                    open=True,
                    check=ConnectionPool.check_connection,
                    kwargs={"row_factory": dict_row, **CONNECT_OPTIONS},
                )
    return _pool


def close_pool():
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


def query(sql, params=()):
    with pool().connection() as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall() if cur.description else cur.rowcount


# ---------------------------------------------------------------- penghitung request

_counts = Counter()
_counts_lock = threading.Lock()
_flusher_started = False


def count_request(name):
    """Catat di memori, lalu tulis ke database tiap 5 detik supaya load test tidak membebani DB."""
    global _flusher_started
    with _counts_lock:
        _counts[name] += 1
        start = not _flusher_started and not app.testing
        if start:
            _flusher_started = True
    if start:
        threading.Thread(target=_flush_loop, daemon=True).start()


def flush_usage():
    if not DATABASE_URL:
        return
    with _counts_lock:
        pending = dict(_counts)
        _counts.clear()
    if not pending:
        return
    try:
        with pool().connection() as conn, conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO usage (customer, requests) VALUES (%s, %s) "
                "ON CONFLICT (customer) "
                "DO UPDATE SET requests = usage.requests + EXCLUDED.requests",
                sorted(pending.items()),
            )
    except psycopg.Error as exc:
        with _counts_lock:
            _counts.update(pending)  # jangan hilang; dicoba lagi di putaran berikutnya
        log.warning("usage belum tersimpan: %s", type(exc).__name__)


def _flush_loop():
    tick = threading.Event()
    while True:
        tick.wait(FLUSH_SECONDS)
        flush_usage()


# ---------------------------------------------------------------- setiap request

NO_SETUP_NEEDED = {"index", "health", "ready", "internal_usage", "static", None}


@app.before_request
def load_user():
    g.user = None
    if request.endpoint in {"health", "ready", "internal_usage"}:
        return
    if request.endpoint not in NO_SETUP_NEEDED and not (DATABASE_URL and app.secret_key):
        abort(503, "DATABASE_URL dan SECRET_KEY belum diatur.")
    if session.get("uid"):
        rows = query(
            "SELECT u.id, u.email, u.customer_id, c.slug, c.name AS customer_name "
            "FROM users u JOIN customers c ON c.id = u.customer_id WHERE u.id = %s",
            (session["uid"],),
        )
        if rows:
            g.user = rows[0]
        else:
            session.clear()
    if request.method == "POST":
        sent = request.form.get("csrf", "")
        if not hmac.compare_digest(sent.encode(), session.get("csrf", "").encode()) or not sent:
            abort(400, "Formulir kedaluwarsa. Muat ulang halaman, lalu coba lagi.")


@app.after_request
def finish(response):
    user = g.get("user")
    count_request(user["slug"] if user else ANONYMOUS)
    response.headers["X-Replica"] = REPLICA
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    if user:
        response.headers["Cache-Control"] = "no-store"
    return response


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    return session["csrf"]


@app.template_filter("wib")
def wib(moment):
    return moment.astimezone(WIB).strftime("%d-%m-%Y %H:%M WIB")


@app.context_processor
def template_globals():
    return {
        "user": g.get("user"),
        "csrf_token": csrf_token,
        "version": VERSION,
        "replica": REPLICA,
        "max_title": MAX_TITLE,
        "max_body": MAX_BODY,
        "max_name": MAX_NAME,
    }


def field(name):
    return request.form.get(name, "").replace("\x00", "").strip()


def start_session(user_id):
    session.clear()
    session["uid"] = user_id


# ---------------------------------------------------------------- halaman


@app.get("/")
def index():
    return render_template("index.html")


def make_slug(name):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40].strip("-")
    return slug or "pelanggan"


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if g.user:
        return redirect(url_for("notes"))
    if request.method == "GET":
        return render_template("signup.html", form={})

    name = field("name")
    raw_email = request.form.get("email", "").replace("\x00", "")
    email = raw_email.strip().lower()
    password = request.form.get("password", "")
    error = None
    local, separator, domain = email.partition("@")
    valid_email = (
        bool(separator)
        and bool(local)
        and bool(domain)
        and raw_email == raw_email.strip()
        and "@" not in domain
        and not any(character.isspace() for character in email)
        and all(domain.split("."))
        and any(domain[index] == "." for index in range(1, len(domain) - 1))
    )
    if not name or len(name) > MAX_NAME:
        error = f"Isi nama organisasi, maksimal {MAX_NAME} karakter."
    elif len(email) > 254 or not valid_email:
        error = "Alamat email tidak valid."
    elif not 8 <= len(password) <= 200:
        error = "Password minimal 8 karakter."
    if error:
        return render_template("signup.html", form=request.form, error=error), 400

    password_hash = generate_password_hash(password, method=HASH_METHOD)
    base = make_slug(name)
    for slug in [base, *(f"{base}-{secrets.token_hex(3)}" for _ in range(4))]:
        try:
            # Satu transaksi: customer dan user pertamanya dibuat bersama, atau tidak sama sekali.
            with pool().connection() as conn:
                customer = conn.execute(
                    "INSERT INTO customers (slug, name) VALUES (%s, %s) RETURNING id", (slug, name)
                ).fetchone()
                user = conn.execute(
                    "INSERT INTO users (customer_id, email, password_hash) VALUES (%s, %s, %s) "
                    "RETURNING id",
                    (customer["id"], email, password_hash),
                ).fetchone()
        except psycopg.errors.UniqueViolation as exc:
            if exc.diag.table_name == "users":
                error = "Email ini sudah terdaftar. Silakan masuk."
                return render_template("signup.html", form=request.form, error=error), 409
            continue  # nama organisasi sama: coba slug lain
        start_session(user["id"])
        log.info("signup customer=%s", slug)
        return redirect(url_for("notes"))
    abort(503, "Pendaftaran gagal. Coba lagi.")


DUMMY_HASH = generate_password_hash(secrets.token_hex(8), method=HASH_METHOD)


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("notes"))
    if request.method == "GET":
        return render_template("login.html", form={})
    rows = query(
        "SELECT u.id, u.password_hash, c.slug FROM users u "
        "JOIN customers c ON c.id = u.customer_id WHERE u.email = %s",
        (field("email").lower(),),
    )
    # Hash tetap dihitung untuk email yang tidak ada, supaya waktu jawabnya sama.
    stored = rows[0]["password_hash"] if rows else DUMMY_HASH
    if not check_password_hash(stored, request.form.get("password", "")[:200]) or not rows:
        error = "Email atau password salah."
        return render_template("login.html", form=request.form, error=error), 401
    start_session(rows[0]["id"])
    log.info("login customer=%s", rows[0]["slug"])
    return redirect(url_for("notes"))


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.get("/notes")
def notes():
    if not g.user:
        return redirect(url_for("login"))
    rows = query(
        "SELECT id, title, body, created_at FROM notes WHERE customer_id = %s "
        "ORDER BY id DESC LIMIT %s",
        (g.user["customer_id"], MAX_LIST),
    )
    return render_template("notes.html", notes=rows)


@app.post("/notes")
def add_note():
    if not g.user:
        return redirect(url_for("login"))
    title, body = field("title"), field("body")
    if not title or len(title) > MAX_TITLE or len(body) > MAX_BODY:
        flash(f"Judul wajib diisi (maks {MAX_TITLE} karakter), isi maks {MAX_BODY} karakter.")
        return redirect(url_for("notes"))
    query(
        "INSERT INTO notes (customer_id, title, body) VALUES (%s, %s, %s)",
        (g.user["customer_id"], title, body),
    )
    log.info("note dibuat customer=%s", g.user["slug"])
    return redirect(url_for("notes"))


@app.post("/notes/<int:note_id>/delete")
def delete_note(note_id):
    if not g.user:
        return redirect(url_for("login"))
    deleted = query(
        "DELETE FROM notes WHERE id = %s AND customer_id = %s", (note_id, g.user["customer_id"])
    )
    if not deleted:
        abort(404)
    log.info("note dihapus customer=%s", g.user["slug"])
    return redirect(url_for("notes"))


# ---------------------------------------------------------------- untuk tim


@app.get("/health")
def health():
    """Proses hidup. Sengaja tidak menyentuh database."""
    return jsonify(status="ok", version=VERSION, replica=REPLICA)


@app.get("/ready")
def ready():
    """Siap melayani pelanggan: env lengkap dan database menjawab."""
    missing = [k for k in ("DATABASE_URL", "SECRET_KEY") if not os.environ.get(k)]
    if missing:
        return jsonify(status="belum siap", missing=missing), 503
    query("SELECT 1")
    return jsonify(status="ok", version=VERSION)


@app.get("/internal/usage")
def internal_usage():
    """Total request per customer sejak awal, untuk metering."""
    sent = request.headers.get("Authorization", "").removeprefix("Bearer ")
    if not USAGE_TOKEN or not hmac.compare_digest(sent.encode(), USAGE_TOKEN.encode()):
        abort(404)
    flush_usage()
    rows = query("SELECT customer, requests FROM usage ORDER BY customer")
    return jsonify(requests={r["customer"]: r["requests"] for r in rows})


# ---------------------------------------------------------------- error


MESSAGES = {
    404: "Halaman tidak ditemukan.",
    405: "Cara akses ini tidak didukung.",
    413: "Data yang dikirim terlalu besar.",
}


def wants_json():
    return request.endpoint in {"health", "ready", "internal_usage"}


@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(405)
@app.errorhandler(413)
@app.errorhandler(503)
def show_error(exc):
    message = MESSAGES.get(exc.code, exc.description)
    if wants_json():
        return jsonify(error=message), exc.code
    return render_template("error.html", code=exc.code, message=message), exc.code


@app.errorhandler(psycopg.OperationalError)
def database_down(exc):
    log.error("database tidak menjawab: %s", type(exc).__name__)
    g.user = None
    if wants_json():
        return jsonify(status="belum siap", error="database tidak menjawab"), 503
    message = "Database sedang tidak bisa dihubungi. Coba lagi sebentar lagi."
    return render_template("error.html", code=503, message=message), 503
