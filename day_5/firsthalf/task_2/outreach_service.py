import sqlite3
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

DB_PATH = "outreach_enforcement.db"

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def get_conn(db_path=None):
    conn = sqlite3.connect(db_path or DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path=None):
    with get_conn(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                company TEXT NOT NULL,
                recipient TEXT NOT NULL,
                subject TEXT NOT NULL,
                body TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'DRAFT',
                sent_at TEXT,
                crm_logged INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.commit()

def create_draft(run_id, company, recipient, subject, body, status="DRAFT", db_path=None):
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO drafts (run_id, company, recipient, subject, body, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (run_id, company, recipient, subject, body, status),
        )
        conn.commit()
        return cur.lastrowid

def approve_draft(draft_id, db_path=None):
    with get_conn(db_path) as conn:
        conn.execute("UPDATE drafts SET status = 'APPROVED' WHERE id = ?", (draft_id,))
        conn.commit()

def reject_draft(draft_id, db_path=None):
    with get_conn(db_path) as conn:
        conn.execute("UPDATE drafts SET status = 'REJECTED' WHERE id = ?", (draft_id,))
        conn.commit()

def get_draft(draft_id, db_path=None):
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM drafts WHERE id = ?", (draft_id,)).fetchone()
    return dict(row) if row else None

def default_mock_crm_log(draft):
    return True

def send_email(draft_id, sent_outbox=None, crm_logger=None, db_path=None):
    draft = get_draft(draft_id, db_path=db_path)
    if not draft:
        raise KeyError(f"Draft {draft_id} not found")

    if draft["status"] == "SENT":
        return {"draft_id": draft_id, "status": "SENT", "skipped_duplicate": True, "crm_logged": bool(draft["crm_logged"])}

    if draft["status"] != "APPROVED":
        raise PermissionError(f"Cannot send draft {draft_id}: status is '{draft['status']}', expected 'APPROVED'")

    if sent_outbox is not None:
        sent_outbox.append({"draft_id": draft_id, "recipient": draft["recipient"], "subject": draft["subject"]})

    crm_fn = crm_logger or default_mock_crm_log
    try:
        crm_ok = bool(crm_fn(draft))
    except Exception:
        crm_ok = False

    with get_conn(db_path) as conn:
        conn.execute(
            "UPDATE drafts SET status = 'SENT', sent_at = ?, crm_logged = ? WHERE id = ?",
            (now_iso(), 1 if crm_ok else 0, draft_id),
        )
        conn.commit()

    return {"draft_id": draft_id, "status": "SENT", "skipped_duplicate": False, "crm_logged": crm_ok}

def run_send_batch(run_id, stop_after=None, sent_outbox=None, crm_logger=None, db_path=None):
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT id FROM drafts WHERE run_id = ? AND status = 'APPROVED' ORDER BY id ASC",
            (run_id,),
        ).fetchall()

    processed = 0
    for row in rows:
        send_email(row["id"], sent_outbox=sent_outbox, crm_logger=crm_logger, db_path=db_path)
        processed += 1
        if stop_after is not None and processed >= stop_after:
            break
    return processed

def create_app(db_path=None):
    app = FastAPI()

    @app.post("/drafts/{draft_id}/send")
    def api_send_draft(draft_id: int):
        try:
            return send_email(draft_id, db_path=db_path)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))

    @app.get("/report")
    def api_report():
        with get_conn(db_path) as conn:
            rows = conn.execute(
                """
                SELECT
                    run_id,
                    COUNT(*) AS total_drafts,
                    SUM(CASE WHEN status IN ('APPROVED', 'SENT') THEN 1 ELSE 0 END) AS approvals,
                    SUM(CASE WHEN status = 'REJECTED' THEN 1 ELSE 0 END) AS rejections,
                    SUM(CASE WHEN status = 'SENT' THEN 1 ELSE 0 END) AS sent
                FROM drafts
                GROUP BY run_id
                ORDER BY run_id ASC
                """
            ).fetchall()
        return {"runs": [dict(r) for r in rows]}

    return app

def get_test_client(db_path=None):
    return TestClient(create_app(db_path=db_path))
