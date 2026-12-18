# Sales Outreach Agent — Testing & Demo

## Architecture
1. **CSV Validation (`validate_csv`):** Checks that all required columns, values, and valid email formats are present before running.
2. **Risk Classification & Policy (`classify_risk`, `enforce_risk_policy`):** Flags defense, healthcare, or compliance prospects as `HIGH` risk and blocks them from auto-approval.
3. **Draft State Machine (`transition_status`):** Enforces valid status moves (`DRAFT -> APPROVED -> SENT` or `DRAFT -> REJECTED`) and blocks skipping approval.
4. **Workflow Runner (`run_complete_workflow`):** Runs all 10 prospects end-to-end and tracks runtime, tokens, cost, drafts created, approvals, rejections, and sent emails.

## How to Run
Run the unit tests and coverage report:
```bash
python -m pytest --cov=safety_workflow --cov-report=term-missing -v --disable-warnings
```

Run the 10-prospect demo table:
```bash
python demo.py
```
