import pytest
from src.agents.bot_templates.registry import bot_template_registry

def test_load_all_built_in_templates():
    templates = bot_template_registry.get_all_templates()
    assert len(templates) >= 24
    ids = [t["id"] for t in templates]
    assert "projects_manager" in ids
    assert "cooper_intel" in ids
    assert "writing_bot" in ids
    assert "seo_aeo_desk" in ids
    assert "outbound_prospecting" in ids
    assert "gtm_loop_closer" in ids
    assert "engineer_supervisor" in ids
    assert "senior_developer" in ids
    assert "qa_security_reviewer" in ids
    assert "figma_bro" in ids
    assert "recruiting_coordinator" in ids
    assert "haggle_bot" in ids
    assert "office_ops_desk" in ids
    assert "customer_support_desk" in ids
    assert "finance_cashflow_controller" in ids
    assert "legal_contract_reviewer" in ids
    assert "product_manager_prd" in ids
    assert "social_media_manager" in ids
    assert "uiux_spec_designer" in ids
    assert "internal_ops_coordinator" in ids
    assert "devsecops_cloud_engineer" in ids
    assert "cloud_systems_architect" in ids
    assert "hr_people_partner" in ids
    assert "chief_of_staff_orchestrator" in ids
    assert "ecommerce_inventory_ops" in ids
    assert "client_delivery_coordinator" in ids

def test_template_structure_and_categories():
    templates = bot_template_registry.get_all_templates()
    departments = {t["department"] for t in templates}
    expected_depts = {
        "Management", "Research", "Content", "Sales",
        "Engineering", "Design", "People", "Finance",
        "Operations", "Legal", "Support", "Product"
    }
    for dept in expected_depts:
        assert dept in departments, f"Missing department {dept}"

def test_template_strict_non_goals():
    pm = bot_template_registry.get_template("projects_manager")
    assert pm is not None
    assert any("specialist" in ng.lower() for ng in pm["non_goals"])
    
    sales = bot_template_registry.get_template("outbound_prospecting")
    assert sales is not None
    assert any("approval" in ng.lower() or "never send" in ng.lower() for ng in sales["non_goals"])
    
    haggle = bot_template_registry.get_template("haggle_bot")
    assert haggle is not None
    assert any("spend" in ng.lower() or "cancel" in ng.lower() or "never" in ng.lower() for ng in haggle["non_goals"])

def test_category_filtering():
    sales_bots = bot_template_registry.get_all_templates(category="Sales")
    assert len(sales_bots) >= 2
    assert all(b["department"] == "Sales" for b in sales_bots)
