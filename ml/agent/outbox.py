"""File d'attente SQLite + journal d'audit. Rien n'est envoyé sans passer par cette file."""
import sqlite3
from datetime import datetime, timedelta, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, student_id TEXT, category TEXT,
  recipient_role TEXT, recipient TEXT, channel TEXT, subject TEXT, body TEXT, priority TEXT,
  status TEXT, requires_consent INTEGER, lint TEXT, reviewer TEXT, reviewed_at TEXT, sent_at TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS audit (ts TEXT, actor TEXT, action TEXT, message_id INTEGER, details TEXT);
"""
STATUSES = ("pending_review", "approved", "rejected", "sent", "blocked_by_safety", "held_no_consent", "failed")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Outbox:
    def __init__(self, path="outputs/outbox.db"):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def audit(self, actor, action, message_id=None, details=""):
        self.db.execute("INSERT INTO audit VALUES (?,?,?,?,?)", (now(), actor, action, message_id, details))
        self.db.commit()

    def add(self, **m):
        m.setdefault("created_at", now())
        cols = ",".join(m)
        cur = self.db.execute(f"INSERT INTO messages ({cols}) VALUES ({','.join('?' * len(m))})", list(m.values()))
        self.db.commit()
        self.audit("agent", "draft_created", cur.lastrowid, f"{m['recipient_role']} / {m['status']}")
        return cur.lastrowid

    def has_recent(self, student_id, days=30):
        since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
        r = self.db.execute("SELECT 1 FROM messages WHERE student_id=? AND created_at>=? AND status!='rejected' LIMIT 1",
                            (student_id, since)).fetchone()
        return r is not None

    def get(self, mid):
        return self.db.execute("SELECT * FROM messages WHERE id=?", (mid,)).fetchone()

    def list(self, status=None, student=None):
        q, a = "SELECT * FROM messages WHERE 1=1", []
        if status:
            q += " AND status=?"; a.append(status)
        if student:
            q += " AND student_id=?"; a.append(student)
        return self.db.execute(q + " ORDER BY (priority='prioritaire') DESC, id", a).fetchall()

    def set_status(self, mid, status, actor, **extra):
        assert status in STATUSES
        sets = ["status=?"] + [f"{k}=?" for k in extra]
        self.db.execute(f"UPDATE messages SET {','.join(sets)} WHERE id=?", [status, *extra.values(), mid])
        self.db.commit()
        self.audit(actor, f"status->{status}", mid, str(extra))
