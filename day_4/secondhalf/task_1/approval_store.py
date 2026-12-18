import sqlite3
from datetime import datetime, timezone

DB_PATH = "approval_workflow.db"

SEED_DRAFTS = [
    (
        "Acme Corp",
        "Expanded B2B automation platform across mid-market teams.",
        "Idea for Acme Corp (SaaS)",
        "Hi Priya, saw that Acme Corp expanded B2B automation across mid-market teams.",
    ),
    (
        "Globex",
        "Launched cloud billing suite for enterprise finance.",
        "Idea for Globex (FinTech)",
        "Hi Arjun, saw that Globex launched a cloud billing suite for enterprise finance.",
    ),
    (
        "Initech",
        "Hiring 20 account executives for regional growth.",
        "Idea for Initech (Enterprise Software)",
        "Hi Meera, saw that Initech is hiring 20 account executives for regional growth.",
    ),
]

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
            CREATE TABLE IF NOT EXISTS drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL,
                research_summary TEXT NOT NULL,
                subject TEXT NOT NULL,
                body TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'DRAFT'
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                draft_id INTEGER NOT NULL,
                decision TEXT NOT NULL,
                reviewer TEXT NOT NULL,
                reason TEXT NOT NULL,
                decided_at TEXT NOT NULL
            )
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM drafts").fetchone()[0]
        if count == 0:
            conn.executemany(
                """
                INSERT INTO drafts (company, research_summary, subject, body, status)
                VALUES (?, ?, ?, ?, 'DRAFT')
                """,
                SEED_DRAFTS,
            )
        conn.commit()

def list_drafts(status=None):
    with get_conn() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM drafts WHERE status = ? ORDER BY id ASC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM drafts ORDER BY id ASC").fetchall()
    return [dict(row) for row in rows]

def list_decisions():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM decisions ORDER BY id ASC").fetchall()
    return [dict(row) for row in rows]

def approve_draft(draft_id, reviewer, reason="Approved as drafted"):
    with get_conn() as conn:
        row = conn.execute("SELECT status FROM drafts WHERE id = ?", (draft_id,)).fetchone()
        if not row:
            raise ValueError(f"Draft not found: {draft_id}")
        if row["status"] != "DRAFT":
            raise ValueError(f"Only DRAFT can be approved, got {row['status']}")
        conn.execute("UPDATE drafts SET status = 'APPROVED' WHERE id = ?", (draft_id,))
        conn.execute(
            """
            INSERT INTO decisions (draft_id, decision, reviewer, reason, decided_at)
            VALUES (?, 'APPROVED', ?, ?, ?)
            """,
            (draft_id, reviewer, reason, now_iso()),
        )
        conn.commit()

def edit_and_approve_draft(draft_id, subject, body, reviewer, reason="Edited and approved"):
    with get_conn() as conn:
        row = conn.execute("SELECT status FROM drafts WHERE id = ?", (draft_id,)).fetchone()
        if not row:
            raise ValueError(f"Draft not found: {draft_id}")
        if row["status"] != "DRAFT":
            raise ValueError(f"Only DRAFT can be edited and approved, got {row['status']}")
        conn.execute(
            "UPDATE drafts SET subject = ?, body = ?, status = 'APPROVED' WHERE id = ?",
            (subject, body, draft_id),
        )
        conn.execute(
            """
            INSERT INTO decisions (draft_id, decision, reviewer, reason, decided_at)
            VALUES (?, 'EDITED_AND_APPROVED', ?, ?, ?)
            """,
            (draft_id, reviewer, reason, now_iso()),
        )
        conn.commit()

def reject_draft(draft_id, reviewer, reason):
    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise ValueError("Rejection reason is required")
    with get_conn() as conn:
        row = conn.execute("SELECT status FROM drafts WHERE id = ?", (draft_id,)).fetchone()
        if not row:
            raise ValueError(f"Draft not found: {draft_id}")
        if row["status"] != "DRAFT":
            raise ValueError(f"Only DRAFT can be rejected, got {row['status']}")
        conn.execute("UPDATE drafts SET status = 'REJECTED' WHERE id = ?", (draft_id,))
        conn.execute(
            """
            INSERT INTO decisions (draft_id, decision, reviewer, reason, decided_at)
            VALUES (?, 'REJECTED', ?, ?, ?)
            """,
            (draft_id, reviewer, clean_reason, now_iso()),
        )
        conn.commit()

def mark_sent(draft_id):
    with get_conn() as conn:
        row = conn.execute("SELECT status FROM drafts WHERE id = ?", (draft_id,)).fetchone()
        if not row:
            raise ValueError(f"Draft not found: {draft_id}")
        if row["status"] != "APPROVED":
            raise ValueError(f"Cannot move to SENT from status {row['status']}")
        conn.execute("UPDATE drafts SET status = 'SENT' WHERE id = ?", (draft_id,))
        conn.commit()
