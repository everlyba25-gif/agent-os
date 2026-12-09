import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.memory.db import memory_db

def test_clone_employee_happy_path(client):
    base_emp = {
        "id": "emp_test_base_01",
        "name": "Base Specialist",
        "role_title": "Specialist",
        "department": "Research",
        "soul_markdown": "Test soul",
        "allowed_tools": ["read_file"]
    }
    create_res = client.post("/employees", json=base_emp)
    assert create_res.status_code == 200

    res = client.post("/employees/emp_test_base_01/clone", json={"custom_name": "Cloned Specialist"})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    cloned = data["employee"]
    assert cloned["name"] == "Cloned Specialist"
    assert cloned["id"] != "emp_test_base_01"
    assert cloned["department"] == "Research"

def test_clone_employee_not_found(client):
    res = client.post("/employees/emp_non_existent/clone", json={})
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()

def test_generate_spec_happy_path_and_house_rules(client):
    res = client.post("/employees/generate-spec", json={
        "prompt": "Bot chuyên đọc hợp đồng pháp lý PDF và tóm tắt rủi ro thanh toán"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    spec = data["spec"]
    assert len(spec["name"]) > 0
    assert len(spec["role_title"]) > 0
    assert "HOUSE RULES" in spec["soul_markdown"]
    assert len(spec["allowed_tools"]) > 0

def test_generate_spec_empty_prompt_edge_case(client):
    res = client.post("/employees/generate-spec", json={"prompt": "  "})
    assert res.status_code == 400
    assert "ít nhất" in res.json()["detail"].lower() or "empty" in res.json()["detail"].lower()

def test_solution_packs_catalog(client):
    res = client.get("/employees/templates?pack=personal")
    assert res.status_code == 200
    data = res.json()
    templates = data["templates"]
    assert len(templates) > 0
    pack_ids = [t["id"] for t in templates]
    assert "personal_copilot" in pack_ids or any(t.get("pack") == "personal" for t in templates)

def test_existing_employees_and_templates_regression(client):
    # Verify existing endpoints still function without regression
    res_list = client.get("/employees")
    assert res_list.status_code == 200
    res_all_tpl = client.get("/employees/templates")
    assert res_all_tpl.status_code == 200
    assert len(res_all_tpl.json()["templates"]) >= 14

