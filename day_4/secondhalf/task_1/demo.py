import os
import weekly_project.day_4.secondhalf.task_1.approval_store as approval_store

if os.path.exists("approval_workflow.db"):
    os.remove("approval_workflow.db")

approval_store.init_db()
approval_store.approve_draft(1, reviewer="ananya", reason="Accurate and concise")
approval_store.edit_and_approve_draft(
    2,
    subject="Quick FinTech note for Globex",
    body="Hi Arjun, congrats on the cloud billing launch. Open to a brief chat?",
    reviewer="ananya",
    reason="Shortened opening line",
)
approval_store.reject_draft(3, reviewer="ananya", reason="Wrong contact role")
approval_store.mark_sent(1)

print("DRAFTS:")
for draft in approval_store.list_drafts():
    print(f"  #{draft['id']} {draft['company']} -> {draft['status']} | {draft['subject']}")

print("\nDECISIONS:")
for entry in approval_store.list_decisions():
    print(
        f"  Draft #{entry['draft_id']} | {entry['decision']} | "
        f"reviewer={entry['reviewer']} | reason={entry['reason']} | time={entry['decided_at']}"
    )
