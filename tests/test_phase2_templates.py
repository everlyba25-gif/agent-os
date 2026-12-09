import pytest
from src.agents.bot_templates.registry import bot_template_registry

def test_product_manager_prd_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("product_manager_prd")
    assert tpl is not None, "product_manager_prd template not found in registry"
    assert tpl["department"] == "Product"
    assert tpl["avatar"] == "💡"
    assert "docs/prd/{feature_slug}_prd.md" in tpl["working_state_files"]
    assert "docs/roadmap.md" in tpl["working_state_files"]
    assert "docs/feature_backlog.json" in tpl["working_state_files"]
    
    # Responsibilities assertions
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "prd" in resps
    assert "acceptance criteria" in resps or "user stories" in resps or "moscow" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("founder" in ng or "approval" in ng for ng in non_goals)
    assert any("code" in ng or "developer" in ng for ng in non_goals)
    assert any("release date" in ng or "promise" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 1
    assert routines[0]["id"] == "routine_weekly_backlog_grooming"
    assert routines[0]["cron_expression"] == "0 10 * * 2"


def test_social_media_manager_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("social_media_manager")
    assert tpl is not None, "social_media_manager template not found in registry"
    assert tpl["department"] == "Content"
    assert tpl["avatar"] == "📱"
    
    # Working state files
    assert "content/social_calendar.md" in tpl["working_state_files"]
    assert "content/posts_queue/{platform}_{date}.md" in tpl["working_state_files"]
    assert "content/brand_voice_guide.md" in tpl["working_state_files"]
    
    # Responsibilities assertions
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "repurpose" in resps or "content" in resps
    assert "calendar" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("never publish" in ng or "approval" in ng for ng in non_goals)
    assert any("debate" in ng or "argument" in ng for ng in non_goals)
    assert any("copyright" in ng or "unverified" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_weekly_content_calendar_plan" in r_ids
    assert "routine_daily_post_staging_sweep" in r_ids


def test_uiux_spec_designer_template_and_figma_bro_alias():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("uiux_spec_designer")
    assert tpl is not None, "uiux_spec_designer template not found in registry"
    assert tpl["department"] == "Design"
    assert tpl["avatar"] == "🎨"
    
    # Working state files
    assert "docs/design_specs/{component}.md" in tpl["working_state_files"]
    assert "docs/design_tokens.json" in tpl["working_state_files"]
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("production" in ng or "unreviewed" in ng for ng in non_goals)
    assert any("tokens" in ng or "arbitrary" in ng for ng in non_goals)
    
    # Figma Bro deprecation and backward compatibility
    figma = bot_template_registry.get_template("figma_bro")
    assert figma is not None
    assert figma.get("deprecated") is True
    assert figma.get("subsumed_by") == "uiux_spec_designer"
    
    # Verify instantiating figma_bro still succeeds
    emp = bot_template_registry.instantiate("figma_bro", {"custom_name": "Legacy Figma Bro"})
    assert emp["id"].startswith("emp_")


def test_internal_ops_coordinator_template_and_office_ops_alias():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("internal_ops_coordinator")
    assert tpl is not None, "internal_ops_coordinator template not found in registry"
    assert tpl["department"] == "Operations"
    assert tpl["avatar"] == "⚙️"
    
    # Working state files
    assert "ops/onboarding_tracker.json" in tpl["working_state_files"]
    assert "ops/company_runbooks.md" in tpl["working_state_files"]
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("permission" in ng or "access" in ng or "admin" in ng for ng in non_goals)
    assert any("policy" in ng or "consent" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 1
    assert routines[0]["id"] == "routine_weekly_ops_hygiene_check"
    assert routines[0]["cron_expression"] == "0 16 * * 5"
    
    # Office Ops Desk deprecation and backward compatibility
    ops = bot_template_registry.get_template("office_ops_desk")
    assert ops is not None
    assert ops.get("deprecated") is True
    assert ops.get("subsumed_by") == "internal_ops_coordinator"
    
    # Verify instantiating office_ops_desk still succeeds
    emp = bot_template_registry.instantiate("office_ops_desk", {"custom_name": "Legacy Office Ops"})
    assert emp["id"].startswith("emp_")


def test_instantiate_product_manager(client):
    res = client.post("/employees/templates/product_manager_prd/instantiate", json={
        "custom_name": "Chief Product Visionary",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Product"
    assert "docs/roadmap.md" in emp["working_state_files"]
    
    # Check routines endpoint
    res_routines = client.get(f"/employees/{emp['id']}/routines")
    assert res_routines.status_code == 200
    routines = res_routines.json()["routines"]
    assert len(routines) >= 1


def test_instantiate_social_media_manager(client):
    res = client.post("/employees/templates/social_media_manager/instantiate", json={
        "custom_name": "Social Growth Sentinel",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Content"
    assert "content/social_calendar.md" in emp["working_state_files"]


def test_instantiate_uiux_spec_designer(client):
    res = client.post("/employees/templates/uiux_spec_designer/instantiate", json={
        "custom_name": "Design Tokens Architect"
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Design"
    assert "docs/design_tokens.json" in emp["working_state_files"]


def test_instantiate_internal_ops_coordinator(client):
    res = client.post("/employees/templates/internal_ops_coordinator/instantiate", json={
        "custom_name": "Workplace Flow Master",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Operations"
    assert "ops/company_runbooks.md" in emp["working_state_files"]



