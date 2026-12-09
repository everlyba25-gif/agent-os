import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.agent_repo import AgentRepository

def test_agent_repo_crud_and_activation(tmp_path):
    mgr = DatabaseConnectionManager(str(tmp_path / "agents.db"))
    repo = AgentRepository(mgr)
    repo.init_schema()

    # Create profile
    repo.create_profile(name="TestAgent", provider="Default", model="claude-3-7-sonnet", soul_content="System soul")
    prof = repo.get_profile_by_name("TestAgent")
    assert prof is not None
    assert prof["name"] == "TestAgent"

    # Set active
    repo.set_active_profile("TestAgent")
    active = repo.get_active_profile()
    assert active["name"] == "TestAgent"

    # List profiles
    profs = repo.get_profiles(include_tests=True)
    assert any(p["name"] == "TestAgent" for p in profs)

    # Save employee
    repo.save_employee({"id": "emp-001", "name": "EmployeeOne", "role_title": "Lead Dev", "department": "Engineering"})
    emp = repo.get_employee("emp-001")
    assert emp is not None
    assert emp["name"] == "EmployeeOne"
    assert emp["role_title"] == "Lead Dev"

    # Delete
    assert repo.delete_profile("TestAgent") is True
    assert repo.delete_employee("emp-001") is True
