import pytest
from safety_workflow import (
    WorkflowSafetyError,
    classify_risk,
    enforce_risk_policy,
    run_complete_workflow,
    transition_status,
    validate_csv,
)

def test_csv_validation_accepts_valid_and_rejects_bad_inputs():
    valid = "company,contact_name,email,industry,research_notes\nAcme,Priya,priya@acme.com,SaaS,Launched v2\n"
    rows = validate_csv(valid)
    assert len(rows) == 1

    with pytest.raises(WorkflowSafetyError, match="empty"):
        validate_csv("   ")

    with pytest.raises(WorkflowSafetyError, match="Missing required columns"):
        validate_csv("company,email\nAcme,priya@acme.com\n")

    with pytest.raises(WorkflowSafetyError, match="no prospect rows"):
        validate_csv("company,contact_name,email,industry,research_notes\n")

    with pytest.raises(WorkflowSafetyError, match="missing value"):
        validate_csv("company,contact_name,email,industry,research_notes\nAcme,,priya@acme.com,SaaS,Notes\n")

    with pytest.raises(WorkflowSafetyError, match="invalid email"):
        validate_csv("company,contact_name,email,industry,research_notes\nAcme,Priya,not-an-email,SaaS,Notes\n")

def test_risk_level_classification_and_enforcement():
    assert classify_risk({"industry": "Defense", "research_notes": "Normal"}) == "HIGH"
    assert classify_risk({"industry": "SaaS", "research_notes": "no research"}) == "MEDIUM"
    assert classify_risk({"industry": "SaaS", "research_notes": "Expanded team"}) == "LOW"

    assert enforce_risk_policy("LOW", "AUTO_APPROVE") is True
    with pytest.raises(WorkflowSafetyError, match="High-risk"):
        enforce_risk_policy("HIGH", "AUTO_APPROVE")

def test_state_machine_transitions():
    assert transition_status("DRAFT", "APPROVED") == "APPROVED"
    assert transition_status("APPROVED", "SENT") == "SENT"
    assert transition_status("DRAFT", "REJECTED") == "REJECTED"

    with pytest.raises(WorkflowSafetyError, match="Invalid transition"):
        transition_status("DRAFT", "SENT")

    with pytest.raises(WorkflowSafetyError, match="Invalid transition"):
        transition_status("REJECTED", "APPROVED")

    with pytest.raises(WorkflowSafetyError, match="Unknown status"):
        transition_status("UNKNOWN", "APPROVED")

def test_complete_workflow_with_ten_prospects():
    csv_data = """company,contact_name,email,industry,research_notes
Acme,Priya,priya@acme.com,SaaS,Expanded team
Globex,Arjun,arjun@globex.io,FinTech,Cloud billing
Initech,Meera,meera@initech.com,Software,Hiring sales
Umbrella,Karthik,karthik@umbrella.io,Cybersecurity,R&D center
Hooli,Divya,divya@hooli.com,Cloud,AI onboarding
Stark,Vikram,vikram@stark.io,Defense,Aerospace telemetry
Wayne,Ananya,ananya@wayne.com,Logistics,Warehouse tracking
Soylent,Rohan,rohan@soylent.com,Retail,Direct ordering
Cyberdyne,Neha,neha@cyberdyne.ai,Healthcare,Clinical compliance
Unknown,Siddharth,sid@unknown.co,Consulting,no research
"""
    res = run_complete_workflow("run_test_10", csv_data)
    assert res["prospects"] == 10
    assert res["drafts_created"] == 10
    assert res["approvals"] == 8
    assert res["rejections"] == 2
    assert res["sent"] == 7
    assert res["tokens"] == 1350
    assert res["cost_usd"] == 0.0027
