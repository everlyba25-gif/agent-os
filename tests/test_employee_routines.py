import pytest
from src.agents.bot_templates.registry import bot_template_registry

def test_instantiate_registers_routine_cron():
    from src.memory.db import memory_db
    
    # 1. Instantiate Cooper with routines enabled
    emp = bot_template_registry.instantiate("cooper_intel", {
        "custom_name": "Cooper Morning Intelligence",
        "enable_routines": True
    })
    assert emp["id"].startswith("emp_")
    
    # Verify cron task was created in memory_db
    crons = memory_db.get_all_cron_tasks()
    emp_crons = [c for c in crons if c.get("agent_profile") == emp["id"]]
    assert len(emp_crons) >= 1
    assert "Daily Morning Intelligence Briefing" in emp_crons[0]["title"]
    assert emp_crons[0]["cron_expression"] == "0 8 * * 1-5"

def test_instantiate_without_routines():
    from src.memory.db import memory_db
    
    emp = bot_template_registry.instantiate("cooper_intel", {
        "custom_name": "Cooper Silent",
        "enable_routines": False
    })
    crons = memory_db.get_all_cron_tasks()
    emp_crons = [c for c in crons if c.get("agent_profile") == emp["id"]]
    assert len(emp_crons) == 0

def test_employee_routines_api_endpoint(client):
    # Instantiate Cooper via API
    res = client.post("/employees/templates/cooper_intel/instantiate", json={
        "custom_name": "Cooper API Test",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp_id = res.json()["employee"]["id"]
    
    # Query routines endpoint
    res_routines = client.get(f"/employees/{emp_id}/routines")
    assert res_routines.status_code == 200
    routines = res_routines.json()["routines"]
    assert len(routines) >= 1
    assert routines[0]["agent_profile"] == emp_id
