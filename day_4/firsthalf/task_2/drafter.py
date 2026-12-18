import json
import sqlite3
from datetime import datetime, timezone
from pydantic import BaseModel, Field

DB_PATH = "outreach_drafts.db"
FIXED_COMPANY_PITCH = (
    "FlowPilot automates repetitive outreach and follow-up tracking for B2B sales teams."
)

class EmailDraft(BaseModel):
    subject: str = Field(min_length=3)
    subject_b: str = Field(min_length=3)
    body: str = Field(min_length=10)
    personalisation_points: list[str] = Field(min_length=1)

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS email_drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                company TEXT NOT NULL,
                contact_name TEXT NOT NULL,
                industry TEXT NOT NULL,
                subject TEXT NOT NULL,
                subject_b TEXT NOT NULL,
                body TEXT NOT NULL,
                personalisation_points TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()

def build_prompt(company, contact_name, industry, research_notes):
    return (
        f"Contact: {contact_name}\n"
        f"Company: {company}\n"
        f"Industry: {industry}\n"
        f"Research Notes: {research_notes}\n"
        f"Pitch: {FIXED_COMPANY_PITCH}\n"
        "Use only facts present in Research Notes and Pitch."
    )

def verify_grounded(draft, research_notes):
    notes_lower = research_notes.lower()
    for point in draft.personalisation_points:
        if point.lower() not in notes_lower:
            raise ValueError(f"Ungrounded claim: {point}")
    return True

def generate_draft(company, contact_name, industry, research_notes):
    _ = build_prompt(company, contact_name, industry, research_notes)
    clean_notes = research_notes.strip()
    if clean_notes == "no research":
        point = "no research"
        subject = f"Quick workflow note for {company}"
        subject_b = f"{contact_name}, idea for {company}"
        body = f"Hi {contact_name}, reaching out to your {industry} team. {FIXED_COMPANY_PITCH}"
    else:
        point = clean_notes
        subject = f"Idea for {company} ({industry})"
        subject_b = f"{contact_name}, quick note on {company}"
        body = (
            f"Hi {contact_name}, saw that {clean_notes} "
            f"For {industry} teams, {FIXED_COMPANY_PITCH}"
        )

    draft = EmailDraft(
        subject=subject,
        subject_b=subject_b,
        body=body,
        personalisation_points=[point],
    )
    verify_grounded(draft, research_notes)
    return draft

def save_draft(run_id, company, contact_name, industry, draft):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO email_drafts (
                run_id, company, contact_name, industry,
                subject, subject_b, body, personalisation_points, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'DRAFT', ?)
            """,
            (
                run_id,
                company,
                contact_name,
                industry,
                draft.subject,
                draft.subject_b,
                draft.body,
                json.dumps(draft.personalisation_points),
                now_iso(),
            ),
        )
        conn.commit()
