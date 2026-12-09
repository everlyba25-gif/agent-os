import pytest
from src.agents.bot_templates.registry import bot_template_registry

def test_devsecops_cloud_engineer_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("devsecops_cloud_engineer")
    assert tpl is not None, "devsecops_cloud_engineer template not found in registry"
    assert tpl["department"] == "Engineering"
    assert tpl["avatar"] == "🛡️"
    assert tpl["pack"] == "engineering"
    
    # Working state files
    assert "security/vulnerabilities.json" in tpl["working_state_files"]
    assert "security/pipeline_audits.md" in tpl["working_state_files"]
    assert "security/incident_runbook.md" in tpl["working_state_files"]
    
    # Responsibilities assertions
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "vulnerabilit" in resps or "cve" in resps
    assert "secret" in resps or "pipeline" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("secret" in ng or "credential" in ng or "key" in ng for ng in non_goals)
    assert any("deploy" in ng or "protection" in ng or "bypass" in ng for ng in non_goals)
    assert any("cve" in ng or "critical" in ng or "dismiss" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_weekly_security_cve_audit" in r_ids
    assert "routine_daily_secret_leak_sweep" in r_ids


def test_cloud_systems_architect_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("cloud_systems_architect")
    assert tpl is not None, "cloud_systems_architect template not found in registry"
    assert tpl["department"] == "Engineering"
    assert tpl["avatar"] == "☁️"
    assert tpl["pack"] == "engineering"
    
    # Working state files
    assert "docs/cloud_architecture/system_topology.md" in tpl["working_state_files"]
    assert "docs/cloud_finops_report.json" in tpl["working_state_files"]
    assert "docs/disaster_recovery_plan.md" in tpl["working_state_files"]
    
    # Responsibilities assertions
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "topology" in resps or "architecture" in resps
    assert "finops" in resps or "cost" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("provision" in ng or "tear down" in ng or "production" in ng for ng in non_goals)
    assert any("backup" in ng or "failover" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 1
    assert routines[0]["id"] == "routine_monthly_cloud_finops_audit"
    assert routines[0]["cron_expression"] == "0 9 1 * *"


def test_hr_people_partner_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("hr_people_partner")
    assert tpl is not None, "hr_people_partner template not found in registry"
    assert tpl["department"] == "People"
    assert tpl["avatar"] == "👥"
    assert tpl["pack"] == "business"
    
    # Working state files
    assert "people/employee_roster.json" in tpl["working_state_files"]
    assert "people/leave_calendar.json" in tpl["working_state_files"]
    assert "people/performance_reviews_tracker.md" in tpl["working_state_files"]
    assert "people/pulse_survey_results.md" in tpl["working_state_files"]
    
    # Responsibilities assertions
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "performance" in resps or "review" in resps
    assert "roster" in resps or "leave" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("compensation" in ng or "salary" in ng or "public" in ng for ng in non_goals)
    assert any("termination" in ng or "disciplinary" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_biweekly_team_milestones_sweep" in r_ids
    assert "routine_quarterly_review_prep_sweep" in r_ids


def test_chief_of_staff_orchestrator_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("chief_of_staff_orchestrator")
    assert tpl is not None, "chief_of_staff_orchestrator template not found in registry"
    assert tpl["department"] == "Management"
    assert tpl["avatar"] == "🧭"
    assert tpl["pack"] == "business"
    
    # Working state files
    assert "strategy/company_initiatives.md" in tpl["working_state_files"]
    assert "strategy/company_okrs.json" in tpl["working_state_files"]
    assert "strategy/executive_blockers.md" in tpl["working_state_files"]
    
    # Responsibilities assertions
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "initiative" in resps or "orchestrat" in resps
    assert "okr" in resps or "blocker" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("pivot" in ng or "strategic" in ng or "consensus" in ng for ng in non_goals)
    assert any("specialist" in ng or "code" in ng or "design" in ng for ng in non_goals)
    assert any("blocker" in ng or "dismiss" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_daily_executive_alignment_sweep" in r_ids
    assert "routine_weekly_okr_health_audit" in r_ids


def test_ecommerce_inventory_ops_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("ecommerce_inventory_ops")
    assert tpl is not None, "ecommerce_inventory_ops template not found in registry"
    assert tpl["department"] == "Operations"
    assert tpl["avatar"] == "📦"
    assert tpl["pack"] == "business"
    
    # Working state files
    assert "ecommerce/inventory_levels.json" in tpl["working_state_files"]
    assert "ecommerce/shipping_exceptions.md" in tpl["working_state_files"]
    assert "ecommerce/returns_log.json" in tpl["working_state_files"]
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("purchase order" in ng or "payment" in ng or "disburse" in ng for ng in non_goals)
    assert any("inventory" in ng or "audit" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_daily_stock_fulfillment_sweep" in r_ids
    assert "routine_weekly_logistics_audit" in r_ids


def test_client_delivery_coordinator_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("client_delivery_coordinator")
    assert tpl is not None, "client_delivery_coordinator template not found in registry"
    assert tpl["department"] == "Operations"
    assert tpl["avatar"] == "🤝"
    assert tpl["pack"] == "business"
    
    # Working state files
    assert "agency/milestones_tracker.json" in tpl["working_state_files"]
    assert "agency/weekly_client_update.md" in tpl["working_state_files"]
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("out-of-scope" in ng or "scope" in ng or "fee" in ng for ng in non_goals)
    assert any("qa" in ng or "unreviewed" in ng or "internal" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 1
    assert routines[0]["id"] == "routine_weekly_client_milestone_staging"


def test_instantiate_devsecops_lead(client):
    res = client.post("/employees/templates/devsecops_cloud_engineer/instantiate", json={
        "custom_name": "Sentinel DevSecOps",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Engineering"
    assert "security/vulnerabilities.json" in emp["working_state_files"]
    
    # Check routines endpoint
    res_routines = client.get(f"/employees/{emp['id']}/routines")
    assert res_routines.status_code == 200
    routines = res_routines.json()["routines"]
    assert len(routines) == 2


def test_instantiate_cloud_architect(client):
    res = client.post("/employees/templates/cloud_systems_architect/instantiate", json={
        "custom_name": "Titan Cloud Architect",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Engineering"
    assert "docs/disaster_recovery_plan.md" in emp["working_state_files"]


def test_instantiate_hr_people_partner(client):
    res = client.post("/employees/templates/hr_people_partner/instantiate", json={
        "custom_name": "Culture & People Guide",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "People"
    assert "people/employee_roster.json" in emp["working_state_files"]


def test_instantiate_chief_of_staff(client):
    res = client.post("/employees/templates/chief_of_staff_orchestrator/instantiate", json={
        "custom_name": "Executive Maestro",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Management"
    assert "strategy/company_okrs.json" in emp["working_state_files"]


def test_instantiate_ecommerce_ops(client):
    res = client.post("/employees/templates/ecommerce_inventory_ops/instantiate", json={
        "custom_name": "FastTrack E-Commerce",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Operations"
    assert "ecommerce/inventory_levels.json" in emp["working_state_files"]


def test_instantiate_client_delivery(client):
    res = client.post("/employees/templates/client_delivery_coordinator/instantiate", json={
        "custom_name": "Nexus Client Success",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Operations"
    assert "agency/milestones_tracker.json" in emp["working_state_files"]





