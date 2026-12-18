import os
import weekly_project.day_4.Part_1.task_2.drafter as drafter

if os.path.exists("outreach_drafts.db"):
    os.remove("outreach_drafts.db")

PROSPECTS = [
    ("Acme Corp", "Priya", "SaaS", "Expanded B2B automation platform across mid-market teams."),
    ("Globex", "Arjun", "FinTech", "Launched cloud billing suite for enterprise finance."),
    ("Initech", "Meera", "Enterprise Software", "Hiring 20 account executives for regional growth."),
    ("Umbrella Tech", "Karthik", "Cybersecurity", "Opened a new R&D center focused on security analytics."),
    ("Unknown Co", "Divya", "Logistics", "no research"),
]

drafter.init_db()
saved = []

for company, contact, industry, notes in PROSPECTS:
    draft = drafter.generate_draft(company, contact, industry, notes)
    drafter.save_draft("run_2026_001", company, contact, industry, draft)
    saved.append((company, draft))

print(f"Saved {len(saved)} drafts with status DRAFT\n")
for company, draft in saved[:3]:
    print(f"=== {company} ===")
    print(f"Subject A: {draft.subject}")
    print(f"Subject B: {draft.subject_b}")
    print(f"Body: {draft.body}")
    print(f"Personalisation Points: {draft.personalisation_points}\n")
