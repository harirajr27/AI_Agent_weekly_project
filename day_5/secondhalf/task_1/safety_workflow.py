import csv
import io
import time

REQUIRED_COLUMNS = {"company", "contact_name", "email", "industry", "research_notes"}
HIGH_RISK_INDUSTRIES = {"defense", "healthcare", "government"}
VALID_TRANSITIONS = {
    "DRAFT": {"APPROVED", "REJECTED"},
    "APPROVED": {"SENT", "REJECTED"},
    "REJECTED": set(),
    "SENT": set(),
}
COST_PER_1K_TOKENS = 0.002

class WorkflowSafetyError(Exception):
    pass

def validate_csv(csv_text):
    if not csv_text or not csv_text.strip():
        raise WorkflowSafetyError("CSV input is empty")
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    if not reader.fieldnames or not REQUIRED_COLUMNS.issubset(set(reader.fieldnames)):
        raise WorkflowSafetyError(f"Missing required columns: {reader.fieldnames}")
    rows = list(reader)
    if not rows:
        raise WorkflowSafetyError("CSV contains no prospect rows")
    for idx, row in enumerate(rows, start=1):
        for col in REQUIRED_COLUMNS:
            val = (row.get(col) or "").strip()
            if not val:
                raise WorkflowSafetyError(f"Row {idx} missing value for '{col}'")
        if "@" not in row["email"]:
            raise WorkflowSafetyError(f"Row {idx} has invalid email '{row['email']}'")
    return rows

def classify_risk(row):
    industry = row["industry"].strip().lower()
    notes = row["research_notes"].strip().lower()
    if industry in HIGH_RISK_INDUSTRIES or "compliance" in notes:
        return "HIGH"
    if notes == "no research":
        return "MEDIUM"
    return "LOW"

def enforce_risk_policy(risk_level, action):
    if risk_level == "HIGH" and action == "AUTO_APPROVE":
        raise WorkflowSafetyError("High-risk prospects cannot be auto-approved")
    return True

def transition_status(current_status, next_status):
    allowed = VALID_TRANSITIONS.get(current_status)
    if allowed is None:
        raise WorkflowSafetyError(f"Unknown status '{current_status}'")
    if next_status not in allowed:
        raise WorkflowSafetyError(f"Invalid transition: {current_status} -> {next_status}")
    return next_status

def run_complete_workflow(run_id, csv_text):
    start = time.perf_counter()
    rows = validate_csv(csv_text)

    drafts = []
    total_tokens = 0
    approvals = 0
    rejections = 0
    sent = 0

    for row in rows:
        risk = classify_risk(row)
        tokens_used = 140 if row["research_notes"].strip() != "no research" else 90
        total_tokens += tokens_used

        status = "DRAFT"
        if risk == "LOW":
            enforce_risk_policy(risk, "AUTO_APPROVE")
            status = transition_status(status, "APPROVED")
            approvals += 1
            status = transition_status(status, "SENT")
            sent += 1
        elif risk == "MEDIUM":
            status = transition_status(status, "APPROVED")
            approvals += 1
        else:
            status = transition_status(status, "REJECTED")
            rejections += 1

        drafts.append(
            {
                "company": row["company"].strip(),
                "contact_name": row["contact_name"].strip(),
                "risk": risk,
                "status": status,
                "tokens": tokens_used,
            }
        )

    elapsed = round(time.perf_counter() - start, 4)
    cost_usd = round((total_tokens / 1000) * COST_PER_1K_TOKENS, 6)

    return {
        "run_id": run_id,
        "prospects": len(rows),
        "time_seconds": elapsed,
        "tokens": total_tokens,
        "cost_usd": cost_usd,
        "drafts_created": len(drafts),
        "approvals": approvals,
        "rejections": rejections,
        "sent": sent,
        "drafts": drafts,
    }
