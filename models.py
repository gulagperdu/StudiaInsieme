"""Database queries shared by several routes. All SQL is parameterized ("?")."""
import sqlite3
from datetime import datetime

from constants import SHEETS_PER_PAGE
from db import get_db
from uploads import delete_upload


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ------------------------------------------------------------------------- users
def get_user(user_id):
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def get_user_by_login(login):
    """Find a user by e-mail or username (case-insensitive)."""
    return get_db().execute(
        "SELECT * FROM users WHERE email = ? OR username = ?", (login, login)
    ).fetchone()


# ------------------------------------------------------------------------- sheets
# Base query: a sheet + its author + average rating. Used as a sub-query by the search.
SHEET_BASE = """
SELECT s.*, u.username AS author_name, u.role AS author_role,
       (SELECT AVG(stars) FROM ratings r WHERE r.sheet_id = s.id) AS avg_rating,
       (SELECT COUNT(*)   FROM ratings r WHERE r.sheet_id = s.id) AS rating_count
FROM sheets s JOIN users u ON u.id = s.author_id
"""

SORTS = {
    "recent": "created_at DESC, id DESC",
    "best": "avg_rating DESC, rating_count DESC, created_at DESC",
}


def _escape_like(text):
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def get_sheet(sheet_id):
    return get_db().execute(
        f"SELECT * FROM ({SHEET_BASE}) WHERE id = ?", (sheet_id,)
    ).fetchone()


def search_sheets(q="", subject="", level="", min_rating=0, sort="recent", page=1):
    """Return (rows, total) for the search page. Hidden sheets are never returned."""
    where, params = ["hidden = 0"], []
    for word in q.split()[:6]:  # every keyword must match somewhere
        like = f"%{_escape_like(word)}%"
        where.append(
            "(title LIKE ? ESCAPE '\\' OR topic LIKE ? ESCAPE '\\' OR content LIKE ? ESCAPE '\\'"
            " OR subject LIKE ? ESCAPE '\\' OR author_name LIKE ? ESCAPE '\\')"
        )
        params += [like] * 5
    if subject:
        where.append("subject = ?")
        params.append(subject)
    if level:
        where.append("level = ?")
        params.append(level)
    if min_rating:
        where.append("avg_rating >= ?")
        params.append(min_rating)

    clause = " AND ".join(where)
    db = get_db()
    total = db.execute(f"SELECT COUNT(*) FROM ({SHEET_BASE}) WHERE {clause}", params).fetchone()[0]
    order = SORTS.get(sort, SORTS["recent"])
    rows = db.execute(
        f"SELECT * FROM ({SHEET_BASE}) WHERE {clause} ORDER BY {order} LIMIT ? OFFSET ?",
        params + [SHEETS_PER_PAGE, (page - 1) * SHEETS_PER_PAGE],
    ).fetchall()
    return rows, total


def purge_sheet(sheet):
    """Delete a sheet, its file, its ratings/comments (cascade) and related reports."""
    db = get_db()
    db.execute(
        "DELETE FROM reports WHERE target_type = 'comment' AND target_id IN"
        " (SELECT id FROM comments WHERE sheet_id = ?)", (sheet["id"],))
    db.execute("DELETE FROM reports WHERE target_type = 'sheet' AND target_id = ?", (sheet["id"],))
    db.execute("DELETE FROM sheets WHERE id = ?", (sheet["id"],))
    db.commit()
    delete_upload(sheet["stored_name"])


# ------------------------------------------------------------------ notifications
def notify(user_id, kind, message, link):
    """Create a notification. The caller commits the transaction."""
    get_db().execute(
        "INSERT INTO notifications (user_id, kind, message, link, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (user_id, kind, message, link, now()),
    )


def unread_count(user_id):
    return get_db().execute(
        "SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0", (user_id,)
    ).fetchone()[0]


# --------------------------------------------------------------------- reports
def add_report(reporter_id, target_type, target_id, reason):
    """Return True if created, False if this user already reported this content."""
    db = get_db()
    try:
        db.execute(
            "INSERT INTO reports (reporter_id, target_type, target_id, reason, created_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (reporter_id, target_type, target_id, reason, now()),
        )
    except sqlite3.IntegrityError:  # UNIQUE constraint: already reported
        db.rollback()
        return False
    db.commit()
    return True
