import os
import weekly_project.day_4.secondhalf.task_2.crm_logger as crm_logger

for path in ("mock_crm.db", "sent_emails.log"):
    if os.path.exists(path):
        os.remove(path)

RUN_ID = "run_2026_001"

approved_items = [
    ("p1", "Idea for Acme Corp", "Hi Priya, quick idea for Acme Corp."),
    ("p2", "Idea for Globex", "Hi Arjun, quick idea for Globex."),
    ("p3", "Idea for Initech", "Hi Meera, quick idea for Initech."),
]

approved_logged = 0
for prospect_id, subject, body in approved_items:
    res = crm_logger.process_decision(RUN_ID, prospect_id, "APPROVED", subject, body)
    if res["logged"]:
        approved_logged += 1

crm_logger.process_decision(RUN_ID, "p1", "APPROVED", "Idea for Acme Corp", "Hi Priya, quick idea for Acme Corp.")

rejected_res = crm_logger.process_decision(RUN_ID, "p4", "REJECTED", "Idea for Umbrella", "Hi Karthik, draft.")
edited_res = crm_logger.process_decision(RUN_ID, "p5", "EDITED", "Updated Hooli subject", "Edited email body for Hooli.")

print(f"Approved 3 -> sent + logged {approved_logged} rows")
print("Rejected 1 -> no CRM row" if not rejected_res["logged"] else "Rejected 1 -> logged")
print("Edited 1 -> logged with edited body" if edited_res["logged"] else "Edited 1 -> not logged")
