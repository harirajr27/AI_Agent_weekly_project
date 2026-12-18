import pytest
from outreach_service import (
    approve_draft,
    create_draft,
    get_draft,
    get_test_client,
    init_db,
    reject_draft,
    run_send_batch,
    send_email,
)


def test_sender_cannot_be_called_for_non_approved_draft(tmp_path):
    db = str(tmp_path / "test.db")
    init_db(db)

    draft_id = create_draft("run_1", "Acme", "priya@acme.com", "Hi", "Body", status="DRAFT", db_path=db)
    rejected_id = create_draft("run_1", "Globex", "arjun@globex.io", "Hi", "Body", status="REJECTED", db_path=db)

    with pytest.raises(PermissionError):
        send_email(draft_id, db_path=db)

    with pytest.raises(PermissionError):
        send_email(rejected_id, db_path=db)


def test_api_bypass_without_approval_returns_403(tmp_path):
    db = str(tmp_path / "test.db")
    init_db(db)

    draft_id = create_draft("run_1", "Acme", "priya@acme.com", "Hi", "Body", status="DRAFT", db_path=db)
    client = get_test_client(db)

    response = client.post(f"/drafts/{draft_id}/send")
    assert response.status_code == 403
    assert get_draft(draft_id, db_path=db)["status"] == "DRAFT"


def test_restart_safety_resumes_without_duplicate_emails(tmp_path):
    db = str(tmp_path / "test.db")
    init_db(db)

    ids = [
        create_draft("run_1", f"Co{i}", f"user{i}@co.com", "Subj", "Body", status="APPROVED", db_path=db)
        for i in range(1, 4)
    ]
    outbox = []

    sent_first_pass = run_send_batch("run_1", stop_after=1, sent_outbox=outbox, db_path=db)
    assert sent_first_pass == 1
    assert len(outbox) == 1

    sent_after_restart = run_send_batch("run_1", sent_outbox=outbox, db_path=db)
    assert sent_after_restart == 2
    assert len(outbox) == 3
    assert [item["draft_id"] for item in outbox] == ids


def test_mock_crm_down_leaves_email_not_marked_as_logged(tmp_path):
    db = str(tmp_path / "test.db")
    init_db(db)

    draft_id = create_draft("run_1", "Acme", "priya@acme.com", "Hi", "Body", status="APPROVED", db_path=db)

    def broken_crm(_draft):
        raise ConnectionError("Mock CRM service unavailable")

    res = send_email(draft_id, crm_logger=broken_crm, db_path=db)
    assert res["status"] == "SENT"
    assert res["crm_logged"] is False
    assert get_draft(draft_id, db_path=db)["crm_logged"] == 0


def test_bonus_report_endpoint_lists_runs_drafts_approvals_rejections(tmp_path):
    db = str(tmp_path / "test.db")
    init_db(db)

    d1 = create_draft("run_2026_01", "Acme", "a@acme.com", "S1", "B1", db_path=db)
    d2 = create_draft("run_2026_01", "Globex", "b@globex.io", "S2", "B2", db_path=db)
    d3 = create_draft("run_2026_01", "Initech", "c@initech.com", "S3", "B3", db_path=db)

    approve_draft(d1, db_path=db)
    approve_draft(d2, db_path=db)
    reject_draft(d3, db_path=db)
    send_email(d1, db_path=db)

    client = get_test_client(db)
    resp = client.get("/report")
    assert resp.status_code == 200
    assert resp.json() == {
        "runs": [
            {
                "run_id": "run_2026_01",
                "total_drafts": 3,
                "approvals": 2,
                "rejections": 1,
                "sent": 1,
            }
        ]
    }
