import asyncio
import sqlite3
import weekly_project.day_4.Part_1.task_1.research as research

PROSPECTS = [
    "Acme Corp",
    "Globex",
    "Initech",
    "Umbrella Tech",
    "Hooli",
    "Stark Systems",
    "Wayne Logistics",
    "Soylent Foods",
    "Cyberdyne",
    "Unknown Co",
]

def test_research_batch_concurrency_db_and_audit(tmp_path, monkeypatch):
    db_file = str(tmp_path / "test_research.db")
    monkeypatch.setattr(research, "DB_PATH", db_file)

    summary = asyncio.run(research.run_research_batch("run_2026_001", PROSPECTS, delay=0.05))
    assert summary["run_id"] == "run_2026_001"
    assert summary["total"] == 10
    assert summary["found"] == 9
    assert summary["missing"] == 1
    assert summary["peak_concurrency"] <= 3

    with sqlite3.connect(db_file) as conn:
        rows = conn.execute(
            "SELECT company, notes FROM prospect_research WHERE run_id = ?",
            ("run_2026_001",),
        ).fetchall()
        audit_rows = conn.execute(
            "SELECT step, status FROM audit_trail WHERE run_id = ?",
            ("run_2026_001",),
        ).fetchall()

    assert len(rows) == 10
    notes_by_company = dict(rows)
    assert notes_by_company["Unknown Co"] == "no research"
    assert len(audit_rows) == 20
