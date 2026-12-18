import sqlite3
import weekly_project.day_4.secondhalf.task_2.crm_logger as crm_logger

def test_crm_logging_idempotency_and_audit_link(tmp_path, monkeypatch):
    db_file = str(tmp_path / "crm.db")
    log_file = str(tmp_path / "sent.log")
    monkeypatch.setattr(crm_logger, "DB_PATH", db_file)
    monkeypatch.setattr(crm_logger, "SENT_LOG_PATH", log_file)

    run_id = "run_2026_001"
    for pid, subj, body in [
        ("p1", "Acme", "Acme body"),
        ("p2", "Globex", "Globex body"),
        ("p3", "Initech", "Initech body"),
    ]:
        res = crm_logger.process_decision(run_id, pid, "APPROVED", subj, body)
        assert res == {"sent": True, "logged": True}

    dup = crm_logger.process_decision(run_id, "p1", "APPROVED", "Acme", "Acme body")
    assert dup == {"sent": False, "logged": False}

    rej = crm_logger.process_decision(run_id, "p4", "REJECTED", "Umbrella", "Umbrella body")
    assert rej == {"sent": False, "logged": False}

    edt = crm_logger.process_decision(run_id, "p5", "EDITED", "Hooli", "Edited body for Hooli")
    assert edt == {"sent": True, "logged": True}

    rows = {r["prospect_id"]: r for r in crm_logger.list_crm_activities(run_id)}
    assert len(rows) == 4
    assert "p4" not in rows
    assert rows["p5"]["body"] == "Edited body for Hooli"

    with sqlite3.connect(db_file) as conn:
        audit_statuses = [
            r[0]
            for r in conn.execute(
                "SELECT status FROM audit_trail WHERE run_id = ? ORDER BY id ASC",
                (run_id,),
            ).fetchall()
        ]
    assert "DUPLICATE_SKIPPED" in audit_statuses
    assert "REJECTED" in audit_statuses
