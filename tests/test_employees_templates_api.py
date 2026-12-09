import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.memory.db import memory_db

client = TestClient(app)

def test_get_templates_list_and_category_filter(client):
    res = client.get("/employees/templates")
    assert res.status_code == 200
    data = res.json()
    assert "templates" in data
    assert len(data["templates"]) >= 12

    # Test filtering by category
    res_sales = client.get("/employees/templates?category=Sales")
    assert res_sales.status_code == 200
    sales_data = res_sales.json()
    assert len(sales_data["templates"]) >= 2
    assert all(t["department"] == "Sales" for t in sales_data["templates"])

def test_get_single_template_detail(client):
    res = client.get("/employees/templates/seo_aeo_desk")
    assert res.status_code == 200
    data = res.json()
    assert "template" in data
    tpl = data["template"]
    assert tpl["id"] == "seo_aeo_desk"
    assert "responsibilities" in tpl
    assert "non_goals" in tpl

def test_get_nonexistent_template(client):
    res = client.get("/employees/templates/nonexistent_xyz")
    assert res.status_code == 404

def test_instantiate_template_endpoint(client):
    res = client.post("/employees/templates/projects_manager/instantiate", json={
        "custom_name": "API Test Project Lead",
        "department": "Management",
        "enable_routines": False
    })
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    emp = data["employee"]
    assert emp["name"] == "API Test Project Lead"
    assert emp["department"] == "Management"
    
    # Verify in DB
    import src.memory.db as db_mod
    db_emp = db_mod.memory_db.get_employee(emp["id"])
    assert db_emp is not None
    assert db_emp["name"] == "API Test Project Lead"


def test_put_employee_endpoint_and_normalization(client):
    """Verify PUT /employees/{id} updates employee and deserializes lists correctly."""
    # First hire an employee
    res_inst = client.post("/employees/templates/writing_bot/instantiate", json={
        "custom_name": "Editor In Chief"
    })
    emp_id = res_inst.json()["employee"]["id"]

    # Now call PUT /employees/{emp_id}
    update_payload = {
        "id": emp_id,
        "name": "Updated Editor In Chief",
        "role_title": "Lead Editor",
        "department": "Content",
        "responsibilities": ["Line editing", "Style adherence"],
        "non_goals": ["Do not rewrite facts", "Never hallucinate quotes"],
        "working_state_files": ["docs/EDITORIAL_STYLE.md"],
        "allowed_tools": ["read_file", "write_file"]
    }
    res_put = client.put(f"/employees/{emp_id}", json=update_payload)
    assert res_put.status_code == 200
    updated_emp = res_put.json()["employee"]
    assert updated_emp["name"] == "Updated Editor In Chief"

    # Now verify GET /employees returns deserialized list types
    res_get = client.get(f"/employees/{emp_id}")
    assert res_get.status_code == 200
    emp_data = res_get.json()["employee"]
    assert isinstance(emp_data["responsibilities"], list)
    assert "Line editing" in emp_data["responsibilities"]
    assert isinstance(emp_data["non_goals"], list)
    assert "Do not rewrite facts" in emp_data["non_goals"]
    assert isinstance(emp_data["working_state_files"], list)
    assert "docs/EDITORIAL_STYLE.md" in emp_data["working_state_files"]


def test_delete_employee_cleans_up_cron_tasks(client):
    """Verify deleting an employee removes their registered cron routines."""
    import src.memory.db as db_mod

    # Instantiate Cooper with routines enabled
    res = client.post("/employees/templates/cooper_intel/instantiate", json={
        "custom_name": "Cooper To Delete",
        "enable_routines": True
    })
    emp_id = res.json()["employee"]["id"]

    # Verify routines exist
    res_routines = client.get(f"/employees/{emp_id}/routines")
    assert res_routines.status_code == 200
    routines = res_routines.json()["routines"]
    assert len(routines) >= 1

    # Now delete the employee
    res_del = client.delete(f"/employees/{emp_id}")
    assert res_del.status_code == 200

    # Verify routines are now deleted
    all_crons = db_mod.memory_db.get_all_cron_tasks()
    emp_crons = [c for c in all_crons if c.get("agent_profile") == emp_id]
    assert len(emp_crons) == 0
