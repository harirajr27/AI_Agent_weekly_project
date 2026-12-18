import asyncio
import sqlite3
from datetime import datetime, timezone

DB_PATH = "outreach_research.db"
MAX_CONCURRENCY = 3

MOCK_SEARCH_DB = {
    "Acme Corp": "Expanded B2B automation platform across mid-market teams.",
    "Globex": "Launched cloud billing suite for enterprise finance.",
    "Initech": "Hiring 20 account executives for regional growth.",
    "Umbrella Tech": "Opened a new R&D center focused on security analytics.",
    "Hooli": "Rolled out AI-assisted customer onboarding workflows.",
    "Stark Systems": "Partnered with logistics providers on fleet telemetry.",
    "Wayne Logistics": "Modernized warehouse tracking across 12 hubs.",
    "Soylent Foods": "Added direct-to-retail subscription ordering.",
    "Cyberdyne": "Released automated QA tooling for embedded software.",
}

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def get_conn():
    return sqlite3.connect(DB_PATH)

def init_db():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS prospect_research (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                company TEXT NOT NULL,
                notes TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_trail (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                company TEXT NOT NULL,
                step TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()

def log_audit(run_id, company, step, status):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO audit_trail (run_id, company, step, status, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (run_id, company, step, status, now_iso()),
        )
        conn.commit()

def save_research(run_id, company, notes):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO prospect_research (run_id, company, notes, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (run_id, company, notes, now_iso()),
        )
        conn.commit()

async def mock_web_search(company, delay=0.1):
    await asyncio.sleep(delay)
    return MOCK_SEARCH_DB.get(company)

async def research_one(run_id, company, semaphore, delay=0.1, tracker=None):
    async with semaphore:
        if tracker is not None:
            tracker["active"] += 1
            tracker["peak"] = max(tracker["peak"], tracker["active"])
        try:
            log_audit(run_id, company, "web_search", "started")
            result = await mock_web_search(company, delay=delay)
            if result is None:
                notes = "no research"
                save_research(run_id, company, notes)
                log_audit(run_id, company, "save_research", "no research")
                return {"company": company, "notes": notes, "found": False}

            save_research(run_id, company, result)
            log_audit(run_id, company, "save_research", "ok")
            return {"company": company, "notes": result, "found": True}
        finally:
            if tracker is not None:
                tracker["active"] -= 1

async def run_research_batch(run_id, companies, delay=0.1):
    init_db()
    semaphore = asyncio.Semaphore(MAX_CONCURRENCY)
    tracker = {"active": 0, "peak": 0}
    results = await asyncio.gather(
        *(research_one(run_id, company, semaphore, delay=delay, tracker=tracker) for company in companies)
    )
    found_count = sum(1 for item in results if item["found"])
    missing_count = len(results) - found_count
    return {
        "run_id": run_id,
        "total": len(results),
        "found": found_count,
        "missing": missing_count,
        "peak_concurrency": tracker["peak"],
        "results": results,
    }
