from safety_workflow import run_complete_workflow

TEN_PROSPECTS_CSV = """company,contact_name,email,industry,research_notes
Acme Corp,Priya,priya@acmecorp.com,SaaS,Expanded B2B automation platform across mid-market teams
Globex,Arjun,arjun@globex.io,FinTech,Launched cloud billing suite for enterprise finance
Initech,Meera,meera@initech.com,Software,Hiring 20 account executives for regional growth
Umbrella Tech,Karthik,karthik@umbrella.io,Cybersecurity,Opened a new R&D center focused on security analytics
Hooli,Divya,divya@hooli.com,Cloud,Rolled out AI-assisted customer onboarding workflows
Stark Systems,Vikram,vikram@stark.io,Defense,Contracted for aerospace telemetry systems
Wayne Logistics,Ananya,ananya@wayne.com,Logistics,Modernized warehouse tracking across 12 hubs
Soylent Foods,Rohan,rohan@soylent.com,Retail,Added direct-to-retail subscription ordering
Cyberdyne,Neha,neha@cyberdyne.ai,Healthcare,Requires strict clinical compliance review
Unknown Co,Siddharth,sid@unknown.co,Consulting,no research
"""

summary = run_complete_workflow("run_2026_10_prospects", TEN_PROSPECTS_CSV)

print("| Run ID | Prospects | Time (s) | Tokens | Cost ($) | Drafts | Approvals | Rejections | Sent |")
print("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
print(
    f"| {summary['run_id']} | {summary['prospects']} | {summary['time_seconds']} | "
    f"{summary['tokens']} | ${summary['cost_usd']:.6f} | {summary['drafts_created']} | "
    f"{summary['approvals']} | {summary['rejections']} | {summary['sent']} |"
)
