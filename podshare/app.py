import os
from datetime import date

import psycopg
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, abort
from flask_wtf.csrf import CSRFProtect
from db import get_conn

load_dotenv()

app = Flask(__name__)
# SECRET_KEY signs the CSRF tokens
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or os.urandom(32).hex()
# Rejects any POST that doesn't carry a valid token
CSRFProtect(app)

STATUSES = ["queued", "listening", "finished", "dropped"]

# Helpers
# ----------------------------------------------------------

def load_form_options(cur):
    """Queries that build the dropdowns / checkboxes"""
    cur.execute("SELECT user_id, username FROM users ORDER BY username")
    users = cur.fetchall()
    cur.execute("""SELECT e.episode_id, s.title || ' - ' || e.title AS label
                   FROM episodes e JOIN shows s ON s.show_id = e.show_id
                   ORDER BY s.title, e.title""")

    episodes = cur.fetchall()
    cur.execute("SELECT tag_id, name FROM tags ORDER BY name")
    tags = cur.fetchall()
    return users, episodes, tags

def to_int(value, lo=None, hi=None):
    """Convert to int or stop the request with 400 Bad Request"""
    try:
        n = int(value)
    except (TypeError, ValueError):
        abort(400, "Invalid number")
    if (lo is not None and n < lo) or (hi is not None and n > hi):
        abort(400, "Number out of range")
    return n

def to_date(value):
    """Convert 'YYYY-MM-DD' to a date or stop the request with 400."""
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        abort(400, "Invalid date")


def read_entry_form(f):
    """Validate form values and return a tuple of SQL parameters.
    Blank strings become NULL; date_finished only allowed when finished."""
    status = f.get("status")
    if status not in STATUSES:
        abort(400, "Invalid status")
    rating = to_int(f["rating"], 1, 5) if f.get("rating") else None
    date_finished = None
    if status == "finished" and f.get("date_finished"):
        date_finished = to_date(f["date_finished"])
    notes = (f.get("notes") or "")[:2000] or None   # cap length
    return (to_int(f.get("user_id")), to_int(f.get("episode_id")), status,
            rating, date_finished, notes)


def render_form(entry, selected_tags, error=None):
    with get_conn() as conn, conn.cursor() as cur:
        users, episodes, tags = load_form_options(cur)
    return render_template("entry_form.html", entry=entry, users=users,
                           episodes=episodes, tags=tags,
                           selected_tags=selected_tags, statuses=STATUSES,
                           error=error)


def form_as_entry(f):
    """Rebuild an 'entry' dict from submitted form data (to redisplay on error)."""
    return {
        "user_id": to_int(f.get("user_id")), "episode_id": to_int(f.get("episode_id")),
        "status": f["status"], "rating": f.get("rating") or None,
        "date_finished": f.get("date_finished") or None,
        "notes": f.get("notes") or None,
    }