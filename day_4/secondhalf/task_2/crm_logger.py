import sqlite3
from datetime import datetime, timezone

DB_PATH = "mock_crm.db"
SENT_LOG_PATH = "sent_emails.log"

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS crm_activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prospect_id TEXT NOT NULL,
                email_subject TEXT NOT NULL,
                body TEXT NOT NULL,
                sent_at TEXT NOT NULL,
                run_id TEXT NOT NULL,
                UNIQUE(run_id, prospect_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_trail (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                prospect_id TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()

def mock_send_email(prospect_id, email_subject, body, sent_at):
    with open(SENT_LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(f"[{sent_at}] TO={prospect_id} | SUBJECT={email_subject} | BODY={body}\n")

def process_decision(run_id, prospect_id, status, email_subject, body):
    init_db()
    timestamp = now_iso()

    if status == "REJECTED":
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO audit_trail (run_id, prospect_id, status, created_at)
                VALUES (?, ?, 'REJECTED', ?)
                """,
                (run_id, prospect_id, timestamp),
            )
            conn.commit()
        return {"sent": False, "logged": False}

    if status not in ("APPROVED", "EDITED"):
        raise ValueError(f"Unsupported status: {status}")

    with get_conn() as conn:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO crm_activities (prospect_id, email_subject, body, sent_at, run_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            (prospect_id, email_subject, body, timestamp, run_id),
        )
        inserted = cursor.rowcount == 1
        conn.execute(
            """
            INSERT INTO audit_trail (run_id, prospect_id, status, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (run_id, prospect_id, f"{status}_LOGGED" if inserted else "DUPLICATE_SKIPPED", timestamp),
        )
        conn.commit()

    if inserted:
        mock_send_email(prospect_id, email_subject, body, timestamp)

    return {"sent": inserted, "logged": inserted}

def list_crm_activities(run_id=None):
    with get_conn() as conn:
        if run_id:
            rows = conn.execute(
                "SELECT * FROM crm_activities WHERE run_id = ? ORDER BY id ASC",
                (run_id,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM crm_activities ORDER BY id ASC").fetchall()
    return [dict(row) for row in rows]
