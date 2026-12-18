# Safety Rules

- **No send without approval:** An email can only be sent after its status is set to `APPROVED`. Anything still in `DRAFT` or `REJECTED` is blocked.
- **Direct API calls are blocked:** Calling `POST /drafts/{id}/send` on an unapproved draft returns `403 Forbidden` and does not send anything.
- **Safe restarts (no duplicate emails):** Once an email goes out, it is marked `SENT` right away. If the agent stops halfway and restarts, it picks up only the remaining `APPROVED` drafts.
- **Honest CRM logging:** If the CRM is down when an email is sent, `crm_logged` stays `False` instead of pretending the log succeeded.
- **Run summary report:** `GET /report` shows each run along with total drafts, approvals, rejections, and sent emails.
