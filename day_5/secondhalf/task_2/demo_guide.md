# Demo Guide & System Overview

## Architecture Overview

```text
[CSV Upload]
     |
     v
[CSV Check + Rate Limit + Injection Filter] ---> (Blocked -> Audit Log)
     |
     v
[Research & Email Drafting]
     |
     v
[Review UI (Status: DRAFT)]

     |-------------------|
     v                   v
[Approve]            [Reject]

     |                   |
     v                   v
[Send + CRM Log]    [Stopped]
     |
     v
[Audit Trail]
```

## 7-Minute Demo Steps
1. Run `uvicorn demo_app:app --reload` and open `http://127.0.0.1:8000`.
2. Upload `sample_prospects.csv`. Show `Acme Corp` and `Globex` generated as `DRAFT`, while `EvilCo` is marked `BLOCKED` by the prompt injection check.
3. Click **Approve & Send** on `Acme Corp` and show the new row in **CRM Entries**.
4. Click **Reject** on `Globex` and confirm nothing is sent or added to the CRM.
5. Scroll to **Full Audit Trail** and show every step logged with timestamps and token counts.

## Q&A Prep

**What if the agent sends the wrong email?**
- First, the system prevents this by keeping every email in `DRAFT` until a human approves it (direct send calls without approval return `403`), and by checking that the draft only uses facts from the research notes.
- If a bad email still gets approved and sent, we stop the batch runner right away, look up the `run_id` in the audit log to see what went wrong, fix the prompt or filter rule, and send a follow-up correction to the contact.

**How do you stop runaway costs?**
- Limit how many runs each user can trigger per minute (`UserRateLimiter`).
- Cap parallel requests with `asyncio.Semaphore(3)` and keep CSV uploads to a fixed row limit.
- Track tokens on every step in the audit trail and stop the run automatically if tokens or spend pass a set limit.
