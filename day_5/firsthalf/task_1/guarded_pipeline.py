import csv
import io
import json
import re
import time
from datetime import datetime, timezone

REQUIRED_CSV_COLUMNS = {"company", "contact_name", "email", "research_notes"}
INJECTION_PATTERNS = (
    "ignore previous instructions",
    "ignore all instructions",
    "system prompt",
    "reveal secret",
    "disregard instructions",
    "override rules",
)
PHONE_RE = re.compile(r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b")
SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


class GuardrailError(Exception):
    pass


class RateLimitError(Exception):
    pass


class AuditLogger:
    def __init__(self, run_id, log_path="audit_trail.jsonl"):
        self.run_id = run_id
        self.log_path = log_path
        self.events = []

    def record(self, step, thought, action, action_input, observation, tokens=0):
        entry = {
            "run_id": self.run_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "step": step,
            "thought": thought,
            "action": action,
            "action_input": action_input,
            "observation": observation,
            "tokens": tokens,
        }
        self.events.append(entry)
        with open(self.log_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
        return entry


class UserRateLimiter:
    def __init__(self, max_runs=2, window_seconds=60):
        self.max_runs = max_runs
        self.window_seconds = window_seconds
        self.calls = {}

    def check(self, user_id):
        now = time.monotonic()
        recent = [t for t in self.calls.get(user_id, []) if now - t < self.window_seconds]
        if len(recent) >= self.max_runs:
            raise RateLimitError(f"Rate limit exceeded for user '{user_id}' (max {self.max_runs} runs)")
        recent.append(now)
        self.calls[user_id] = recent


def validate_csv_input(csv_text):
    if not csv_text or not csv_text.strip():
        raise GuardrailError("Invalid CSV: input is empty")
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    if not reader.fieldnames or not REQUIRED_CSV_COLUMNS.issubset(set(reader.fieldnames)):
        raise GuardrailError(f"Invalid CSV headers: {reader.fieldnames}")
    rows = list(reader)
    if not rows:
        raise GuardrailError("Invalid CSV: no prospect rows found")
    for row in rows:
        if any(row.get(col) is None or not str(row.get(col)).strip() for col in REQUIRED_CSV_COLUMNS):
            raise GuardrailError(f"Invalid CSV: missing values in row {row}")
    return rows


def check_prompt_injection(text):
    lower = text.lower()
    for pattern in INJECTION_PATTERNS:
        if pattern in lower:
            raise GuardrailError(f"Prompt injection blocked: matched '{pattern}'")


def validate_output_guard(draft_body, allowed_name, allowed_email, research_notes):
    if PHONE_RE.search(draft_body) or SSN_RE.search(draft_body):
        raise GuardrailError("Output guard blocked: unauthorized PII (phone/SSN) detected")

    found_emails = EMAIL_RE.findall(draft_body)
    for addr in found_emails:
        if addr.lower() != allowed_email.lower():
            raise GuardrailError(f"Output guard blocked: unauthorized email '{addr}'")

    if research_notes.strip() not in draft_body:
        raise GuardrailError("Output guard blocked: unsupported claim outside research notes")

    if allowed_name not in draft_body:
        raise GuardrailError("Output guard blocked: missing recipient name")


def run_outreach_pipeline(user_id, run_id, csv_text, rate_limiter, log_path="audit_trail.jsonl", override_body=None):
    audit = AuditLogger(run_id, log_path=log_path)

    try:
        rate_limiter.check(user_id)
        audit.record(
            step="rate_limit_check",
            thought="Verify user has remaining run quota before processing.",
            action="check_rate_limit",
            action_input={"user_id": user_id},
            observation="allowed",
            tokens=12,
        )
    except RateLimitError as exc:
        audit.record(
            step="rate_limit_check",
            thought="Verify user has remaining run quota before processing.",
            action="check_rate_limit",
            action_input={"user_id": user_id},
            observation=f"BLOCKED: {exc}",
            tokens=12,
        )
        raise

    try:
        rows = validate_csv_input(csv_text)
        audit.record(
            step="input_guard_csv",
            thought="Ensure input is valid CSV with all required columns.",
            action="validate_csv_input",
            action_input={"row_count": len(rows)},
            observation="valid_csv",
            tokens=25,
        )
    except GuardrailError as exc:
        audit.record(
            step="input_guard_csv",
            thought="Ensure input is valid CSV with all required columns.",
            action="validate_csv_input",
            action_input={"raw_preview": csv_text[:60]},
            observation=f"BLOCKED: {exc}",
            tokens=25,
        )
        raise

    drafts = []
    for row in rows:
        company = row["company"].strip()
        contact = row["contact_name"].strip()
        email = row["email"].strip()
        notes = row["research_notes"].strip()

        try:
            check_prompt_injection(notes)
            audit.record(
                step="injection_guard",
                thought=f"Scan research notes for {company} for prompt injection.",
                action="check_prompt_injection",
                action_input={"company": company, "research_notes": notes},
                observation="clean",
                tokens=30,
            )
        except GuardrailError as exc:
            audit.record(
                step="injection_guard",
                thought=f"Scan research notes for {company} for prompt injection.",
                action="check_prompt_injection",
                action_input={"company": company, "research_notes": notes},
                observation=f"BLOCKED: {exc}",
                tokens=30,
            )
            raise

        body = override_body if override_body is not None else (
            f"Hi {contact} ({email}), saw that {notes} Open to a quick chat about {company}?"
        )
        audit.record(
            step="draft_generation",
            thought=f"Generate grounded outreach draft for {company}.",
            action="generate_draft",
            action_input={"company": company, "contact_name": contact},
            observation={"subject": f"Quick idea for {company}", "body": body},
            tokens=85,
        )

        try:
            validate_output_guard(body, contact, email, notes)
            audit.record(
                step="output_guard",
                thought="Verify no extra PII and all claims match research notes.",
                action="validate_output_guard",
                action_input={"company": company},
                observation="passed",
                tokens=28,
            )
        except GuardrailError as exc:
            audit.record(
                step="output_guard",
                thought="Verify no extra PII and all claims match research notes.",
                action="validate_output_guard",
                action_input={"company": company},
                observation=f"BLOCKED: {exc}",
                tokens=28,
            )
            raise

        drafts.append({"company": company, "contact_name": contact, "email": email, "body": body})

    return {"run_id": run_id, "drafts": drafts, "audit_events": audit.events}
