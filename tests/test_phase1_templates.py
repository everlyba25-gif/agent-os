import pytest
from src.agents.bot_templates.registry import bot_template_registry

def test_customer_support_desk_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("customer_support_desk")
    assert tpl is not None, "customer_support_desk template not found in registry"
    assert tpl["department"] == "Support"
    assert tpl["avatar"] == "🎧"
    assert "support/active_tickets.json" in tpl["working_state_files"]
    assert "support/draft_replies/{ticket_id}.md" in tpl["working_state_files"]
    assert "support/faq_kb.json" in tpl["working_state_files"]
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("never send" in ng or "approval" in ng for ng in non_goals)
    assert any("refund" in ng or "compensation" in ng or "discount" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_daily_ticket_sweep" in r_ids
    assert "routine_weekly_support_quality_report" in r_ids


def test_finance_cashflow_controller_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("finance_cashflow_controller")
    assert tpl is not None, "finance_cashflow_controller template not found in registry"
    assert tpl["department"] == "Finance"
    assert tpl["avatar"] == "💵"
    
    # Working state files
    assert "finance/cashflow_ledger.json" in tpl["working_state_files"]
    assert "finance/invoices_ar_ap.json" in tpl["working_state_files"]
    assert "finance/saas_spend_audit.md" in tpl["working_state_files"]
    assert "finance/weekly_financial_health.md" in tpl["working_state_files"]
    
    # Subsumed haggle_bot capabilities
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "saas" in resps or "subscription" in resps
    assert "overdue" in resps or "ar" in resps or "invoices" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("bank" in ng or "transfer" in ng or "spend" in ng for ng in non_goals)
    assert any("approval" in ng or "signoff" in ng for ng in non_goals)
    assert any("ledger" in ng or "delete" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_daily_overdue_invoices_sweep" in r_ids
    assert "routine_monthly_saas_spend_audit" in r_ids


def test_legal_contract_reviewer_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("legal_contract_reviewer")
    assert tpl is not None, "legal_contract_reviewer template not found in registry"
    assert tpl["department"] == "Legal"
    assert tpl["avatar"] == "⚖️"
    
    # Working state files
    assert "contracts/reviews/{contract_name}_risk_assessment.md" in tpl["working_state_files"]
    assert "contracts/active_obligations.json" in tpl["working_state_files"]
    
    # 7 legal hotspots in responsibilities
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "liability" in resps or "indemnity" in resps
    assert "intellectual property" in resps or "ip" in resps
    assert "termination" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("attorney" in ng or "counsel" in ng or "legal advice" in ng for ng in non_goals)
    assert any("sign" in ng or "seal" in ng or "execute" in ng for ng in non_goals)
    assert any("delete" in ng or "modify original" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 1
    assert routines[0]["id"] == "routine_contract_auto_renewal_alert"
    assert routines[0]["cron_expression"] == "0 9 * * 1"


def test_haggle_bot_deprecation_and_redirect():
    bot_template_registry.load_templates()
    
    # Verify haggle_bot is marked deprecated and points to finance_cashflow_controller
    haggle = bot_template_registry.get_template("haggle_bot")
    assert haggle is not None
    assert haggle.get("deprecated") is True
    assert haggle.get("subsumed_by") == "finance_cashflow_controller"
    
    # Verify instantiating haggle_bot still works smoothly for backward compatibility
    emp = bot_template_registry.instantiate("haggle_bot", {"custom_name": "Legacy Haggle Test"})
    assert emp["id"].startswith("emp_")
    assert "Haggle" in emp["name"]
    # Verify spend audit non-goals are preserved
    assert any("spend" in ng.lower() or "cancel" in ng.lower() for ng in emp["non_goals"])


def test_instantiate_customer_support_desk(client):
    res = client.post("/employees/templates/customer_support_desk/instantiate", json={
        "custom_name": "Frontline Support Hero",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Support"
    assert "support/active_tickets.json" in emp["working_state_files"]
    
    # Check routines endpoint
    res_routines = client.get(f"/employees/{emp['id']}/routines")
    assert res_routines.status_code == 200
    routines = res_routines.json()["routines"]
    assert len(routines) == 2


def test_instantiate_finance_controller(client):
    res = client.post("/employees/templates/finance_cashflow_controller/instantiate", json={
        "custom_name": "Chief Cashflow Auditor",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Finance"
    assert "finance/cashflow_ledger.json" in emp["working_state_files"]


def test_instantiate_legal_reviewer(client):
    res = client.post("/employees/templates/legal_contract_reviewer/instantiate", json={
        "custom_name": "Counsel Risk Sentinel",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Legal"
    assert "contracts/active_obligations.json" in emp["working_state_files"]




