import sqlite3
import pytest
import weekly_project.day_4.Part_1.task_2.drafter as drafter

def test_structured_draft_and_db_storage(tmp_path, monkeypatch):
    db_file = str(tmp_path / "drafts.db")
    monkeypatch.setattr(drafter, "DB_PATH", db_file)
    drafter.init_db()

    notes = "Expanded B2B automation platform across mid-market teams."
    draft = drafter.generate_draft("Acme Corp", "Priya", "SaaS", notes)
    assert draft.subject
    assert draft.subject_b
    assert draft.subject != draft.subject_b
    assert draft.personalisation_points == [notes]

    drafter.save_draft("run_2026_001", "Acme Corp", "Priya", "SaaS", draft)
    with sqlite3.connect(db_file) as conn:
        row = conn.execute(
            "SELECT status, subject, subject_b FROM email_drafts WHERE company = ?",
            ("Acme Corp",),
        ).fetchone()
    assert row == ("DRAFT", draft.subject, draft.subject_b)

def test_guardrail_rejects_ungrounded_claim():
    notes = "Expanded B2B automation platform across mid-market teams."
    bad_draft = drafter.EmailDraft(
        subject="Idea for Acme Corp",
        subject_b="Priya, quick note",
        body="Hi Priya, heard you raised $100M.",
        personalisation_points=["Raised $100M Series D"],
    )
    with pytest.raises(ValueError):
        drafter.verify_grounded(bad_draft, notes)
