import pytest
import weekly_project.day_4.secondhalf.task_1.approval_store as approval_store

def test_approve_edit_reject_and_sent_guards(tmp_path, monkeypatch):
    monkeypatch.setattr(approval_store, "DB_PATH", str(tmp_path / "workflow.db"))
    approval_store.init_db()

    with pytest.raises(ValueError):
        approval_store.mark_sent(1)

    with pytest.raises(ValueError):
        approval_store.reject_draft(3, reviewer="ananya", reason="   ")

    approval_store.approve_draft(1, reviewer="ananya", reason="Good to send")
    approval_store.edit_and_approve_draft(
        2,
        subject="Updated Globex subject",
        body="Updated Globex body",
        reviewer="ananya",
        reason="Tightened copy",
    )
    approval_store.reject_draft(3, reviewer="ananya", reason="Wrong contact role")

    with pytest.raises(ValueError):
        approval_store.mark_sent(3)

    approval_store.mark_sent(1)

    drafts = {d["id"]: d for d in approval_store.list_drafts()}
    assert drafts[1]["status"] == "SENT"
    assert drafts[2]["status"] == "APPROVED"
    assert drafts[2]["subject"] == "Updated Globex subject"
    assert drafts[3]["status"] == "REJECTED"
    assert len(approval_store.list_decisions()) == 3
