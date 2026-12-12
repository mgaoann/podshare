import os
from datetime import date

import psycopg
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, abort
from flask_wtf.csrf import CSRFProtect
from db import get_conn

load_dotenv()

app = Flask(__name__)
# SECRET_KEY signs the CSRF tokens. It must come from the environment, not the code.
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or os.urandom(32).hex()
# Rejects any POST that doesn't carry a valid token from one of our own forms.
CSRFProtect(app)

# Mirrors the CHECK constraint on library_entries.status
STATUSES = ["queued", "listening", "finished", "dropped"]

# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------
def load_form_options(cur):
    """Queries that build the dropdowns / checkboxes (nothing hardcoded)."""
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
    """Convert to int or stop the request with 400 Bad Request."""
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
        "version": to_int(f["version"]) if f.get("version") else None,
    }


# ---------------------------------------------------------------
# Requirement 1: add / edit / delete library entries
# ---------------------------------------------------------------
@app.route("/")
def home():
    return redirect(url_for("list_entries"))

@app.route("/entries")
def list_entries():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT le.entry_id, u.username, s.title AS show_title,
                   e.title AS episode_title, le.status, le.rating,
                   le.date_finished
            FROM library_entries le
            JOIN users u    ON u.user_id = le.user_id
            JOIN episodes e ON e.episode_id = le.episode_id
            JOIN shows s    ON s.show_id = e.show_id
            ORDER BY le.entry_id DESC
            LIMIT 100""")
        rows = cur.fetchall()
    return render_template("entries.html", entries=rows)

@app.route("/entries/new", methods=["GET", "POST"])
def new_entry():
    if request.method == "POST":
        selected = [to_int(t) for t in request.form.getlist("tag_ids")]
        try:
            # One transaction: the entry and all its tags succeed or fail together.
            with get_conn() as conn, conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO library_entries
                      (user_id, episode_id, status, rating, date_finished, notes)
                    VALUES (%s,%s,%s,%s,%s,%s) RETURNING entry_id""",
                    read_entry_form(request.form))
                entry_id = cur.fetchone()["entry_id"]
                for tag_id in selected:
                    cur.execute("INSERT INTO entry_tags (entry_id, tag_id) "
                                "VALUES (%s,%s)", (entry_id, tag_id))
            return redirect(url_for("list_entries"))
        except psycopg.errors.UniqueViolation:
            return render_form(form_as_entry(request.form), selected,
                               "That user already has this episode in their library.")
        except psycopg.errors.IntegrityError as e:
            return render_form(form_as_entry(request.form), selected,
                               f"Invalid data: {e.diag.message_primary}")
    return render_form(None, [])

@app.route("/entries/<int:entry_id>/edit", methods=["GET", "POST"])
def edit_entry(entry_id):
    if request.method == "POST":
        selected = [to_int(t) for t in request.form.getlist("tag_ids")]
        version = to_int(request.form.get("version"))   # version the user was editing
        conflict = False
        try:
            # Default isolation level (READ COMMITTED) is enough here because the
            # UPDATE below takes a row lock, and optimistic locking (the version
            # check) catches lost updates. See STAGE3.md.
            with get_conn() as conn, conn.cursor() as cur:
                cur.execute("""UPDATE library_entries
                               SET user_id=%s, episode_id=%s, status=%s,
                                   rating=%s, date_finished=%s, notes=%s,
                                   version = version + 1
                               WHERE entry_id=%s AND version=%s""",
                            read_entry_form(request.form) + (entry_id, version))
                if cur.rowcount == 0:
                    # Someone else changed (or deleted) this entry since the form loaded
                    conflict = True
                    conn.rollback()
                else:
                    # Replace the tag set: delete old rows, insert the new ones
                    cur.execute("DELETE FROM entry_tags WHERE entry_id=%s", (entry_id,))
                    for tag_id in selected:
                        cur.execute("INSERT INTO entry_tags (entry_id, tag_id) "
                                    "VALUES (%s,%s)", (entry_id, tag_id))
            if conflict:
                with get_conn() as conn, conn.cursor() as cur:
                    cur.execute("SELECT * FROM library_entries WHERE entry_id=%s", (entry_id,))
                    fresh = cur.fetchone()
                    if fresh is None:
                        abort(404)
                    cur.execute("SELECT tag_id FROM entry_tags WHERE entry_id=%s", (entry_id,))
                    fresh_tags = [r["tag_id"] for r in cur.fetchall()]
                return render_form(fresh, fresh_tags,
                                   "Someone else changed this entry while you were editing. "
                                   "The latest saved version is shown below; re-apply your "
                                   "changes if you still want them.")
            return redirect(url_for("list_entries"))
        except psycopg.errors.UniqueViolation:
            e = form_as_entry(request.form); e["entry_id"] = entry_id
            return render_form(e, selected,
                               "That user already has this episode in their library.")
        except psycopg.errors.IntegrityError as ex:
            e = form_as_entry(request.form); e["entry_id"] = entry_id
            return render_form(e, selected,
                               f"Invalid data: {ex.diag.message_primary}")

    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM library_entries WHERE entry_id=%s", (entry_id,))
        entry = cur.fetchone()
        if entry is None:
            abort(404)
        cur.execute("SELECT tag_id FROM entry_tags WHERE entry_id=%s", (entry_id,))
        selected = [r["tag_id"] for r in cur.fetchall()]
    return render_form(entry, selected)

@app.route("/entries/<int:entry_id>/delete", methods=["POST"])
def delete_entry(entry_id):
    with get_conn() as conn, conn.cursor() as cur:
        # entry_tags rows are removed automatically (ON DELETE CASCADE)
        cur.execute("DELETE FROM library_entries WHERE entry_id=%s", (entry_id,))
    return redirect(url_for("list_entries"))

# ---------------------------------------------------------------
# Requirement 2: filterable report with statistics
# ---------------------------------------------------------------
@app.route("/report")
def report():
    args = request.args
    where, params = ["1=1"], []

    # Only fixed SQL fragments are concatenated into the query string.
    # User-supplied VALUES always travel as %s parameters (SQL-injection safe).
    # Each value is also validated (type/range/whitelist) before it is used.
    if args.get("user_id"):
        where.append("le.user_id = %s");        params.append(to_int(args["user_id"]))
    if args.get("genre_id"):
        where.append("s.genre_id = %s");        params.append(to_int(args["genre_id"]))
    if args.get("status"):
        if args["status"] not in STATUSES:
            abort(400, "Invalid status")
        where.append("le.status = %s");         params.append(args["status"])
    if args.get("date_from"):
        where.append("le.date_finished >= %s"); params.append(to_date(args["date_from"]))
    if args.get("date_to"):
        where.append("le.date_finished <= %s"); params.append(to_date(args["date_to"]))
    if args.get("min_rating"):
        where.append("le.rating >= %s");        params.append(to_int(args["min_rating"], 1, 5))
    where_sql = " AND ".join(where)

    base_from = """
        FROM library_entries le
        JOIN episodes e ON e.episode_id = le.episode_id
        JOIN shows s    ON s.show_id = e.show_id
        JOIN genres g   ON g.genre_id = s.genre_id
        JOIN users u    ON u.user_id = le.user_id"""

    with get_conn() as conn, conn.cursor() as cur:
        # The report runs several queries (rows, statistics, dropdown lists). Run them
        # in ONE read-only REPEATABLE READ transaction so they all see the same
        # snapshot; otherwise a concurrent write between queries could make the
        # summary numbers disagree with the rows shown. See STAGE3.md.
        conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        conn.read_only = True

        # Detail rows
        cur.execute(f"""
            SELECT u.username, s.title AS show_title, e.title AS episode_title,
                   g.name AS genre, e.duration_min, le.status, le.rating,
                   le.date_finished,
                   (SELECT string_agg(t.name, ', ' ORDER BY t.name)
                    FROM entry_tags et JOIN tags t ON t.tag_id = et.tag_id
                    WHERE et.entry_id = le.entry_id) AS tags
            {base_from}
            WHERE {where_sql}
            ORDER BY le.date_finished DESC NULLS LAST, s.title, e.title""", params)
        rows = cur.fetchall()

        # Summary statistics over the same filtered set
        cur.execute(f"""
            SELECT COUNT(*) AS total_entries,
                   ROUND(AVG(le.rating), 2) AS avg_rating,
                   ROUND(SUM(e.duration_min) / 60.0, 1) AS total_hours,
                   ROUND(AVG(e.duration_min), 1) AS avg_episode_min,
                   ROUND(100.0 * COUNT(*) FILTER (WHERE le.status = 'finished')
                         / NULLIF(COUNT(*), 0), 1) AS completion_pct
            {base_from}
            WHERE {where_sql}""", params)
        stats = cur.fetchone()

        # Dropdown options built from the database
        cur.execute("SELECT genre_id, name FROM genres ORDER BY name")
        genres = cur.fetchall()
        cur.execute("SELECT user_id, username FROM users ORDER BY username")
        users = cur.fetchall()

    return render_template("report.html", rows=rows, stats=stats,
                           genres=genres, users=users, args=args,
                           statuses=STATUSES)

if __name__ == "__main__":
    # Debug mode exposes an interactive console that lets anyone who reaches it run
    # code on your machine, so it is OFF unless you explicitly set FLASK_DEBUG=1.
    app.run(host="127.0.0.1", debug=os.environ.get("FLASK_DEBUG") == "1")