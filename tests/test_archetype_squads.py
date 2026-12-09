import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.memory.db import memory_db
from src.agents.employee_manager import employee_manager
from src.agents.bot_templates.archetypes import (
    ARCHETYPE_DEFINITIONS,
    get_archetype,
    get_all_archetypes,
)
from src.agents.bot_templates.registry import bot_template_registry

client = TestClient(app)

def test_archetypes_registry_definitions():
    """Verify all 5 canonical archetypes are registered with valid templates."""
    archetypes = get_all_archetypes()
    assert len(archetypes) == 5
    
    expected_ids = {"tech_startup", "ecommerce", "agency", "sme", "solo"}
    actual_ids = {a["id"] for a in archetypes}
    assert expected_ids == actual_ids
    
    for arch in archetypes:
        assert "name" in arch
        assert "icon" in arch
        assert "color" in arch
        assert "tagline" in arch
        assert "description" in arch
        assert "squad_templates" in arch
        assert len(arch["squad_templates"]) >= 4
        
        # Ensure every bot template in the squad actually exists in bot_template_registry
        for bot in arch["squad_templates"]:
            tpl = bot_template_registry.get_template(bot["id"])
            assert tpl is not None, f"Bot template {bot['id']} in archetype {arch['id']} must exist in registry"
            assert bot["name"] == tpl["name"]
            assert bot["avatar"] == tpl["avatar"]
            assert bot["department"] == tpl["department"]


def test_get_single_archetype():
    """Verify get_archetype retrieves specific archetype or None."""
    saas = get_archetype("tech_startup")
    assert saas is not None
    assert saas["name"] == "Tech SaaS Startup Squad"
    assert "product_manager_prd" in saas["squad_bot_ids"]
    assert "senior_developer" in saas["squad_bot_ids"]
    
    assert get_archetype("non_existent_archetype") is None


def test_api_get_archetypes():
    """Verify GET /api/v1/employees/archetypes returns 5 squads."""
    response = client.get("/api/v1/employees/archetypes")
    assert response.status_code == 200
    data = response.json()
    assert "archetypes" in data
    assert len(data["archetypes"]) == 5
    arch_map = {a["id"]: a for a in data["archetypes"]}
    assert "tech_startup" in arch_map
    assert "ecommerce" in arch_map
    assert "agency" in arch_map
    assert "sme" in arch_map
    assert "solo" in arch_map


def test_api_instantiate_squad_and_idempotency():
    """Verify batch instantiation recruits all bots and subsequent call skips existing."""
    # Clean up any pre-existing test bots from tech_startup squad
    for bot_id in ["product_manager_prd", "senior_developer", "qa_security_reviewer", "uiux_spec_designer", "gtm_loop_closer"]:
        all_emps = employee_manager.get_all_employees()
        for e in all_emps:
            if bot_id in e.get("id", "") or e.get("id") == f"emp_{bot_id}":
                memory_db.delete_employee(e["id"])

    # 1st call: Should instantiate all missing bots
    resp1 = client.post("/api/v1/employees/archetypes/tech_startup/instantiate-squad")
    assert resp1.status_code == 200
    data1 = resp1.json()
    assert data1["status"] == "success"
    assert data1["archetype_id"] == "tech_startup"
    assert data1["created_count"] >= 1
    assert data1["total_squad_count"] == 5

    # 2nd call: Must be idempotent (skip all already created bots)
    resp2 = client.post("/api/v1/employees/archetypes/tech_startup/instantiate-squad")
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert data2["created_count"] == 0
    assert data2["skipped_count"] == 5


def test_api_instantiate_sme_hierarchy():
    """Verify SME squad sets up reporting lines to chief_of_staff_orchestrator."""
    resp = client.post("/api/v1/employees/archetypes/sme/instantiate-squad")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    
    # Check that employees now report to chief of staff
    all_emps = employee_manager.get_all_employees()
    cos_emp = next((e for e in all_emps if "chief_of_staff" in e.get("id", "") or e.get("role_title") == "Chief of Staff & Orchestrator"), None)
    assert cos_emp is not None
    
    # Check that hr_people_partner reports to cos_emp["id"]
    hr_emp = next((e for e in all_emps if "hr_people_partner" in e.get("id", "") or "HR" in e.get("name", "")), None)
    if hr_emp and hr_emp["id"] != cos_emp["id"]:
        assert hr_emp.get("reports_to") == cos_emp["id"]


def test_api_instantiate_invalid_archetype():
    """Verify 404 on invalid archetype ID."""
    resp = client.post("/api/v1/employees/archetypes/invalid_xyz/instantiate-squad")
    assert resp.status_code == 404
