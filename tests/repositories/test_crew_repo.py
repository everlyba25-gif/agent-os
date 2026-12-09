import pytest
import sqlite3
from src.repositories.crew_repo import CrewRepository

@pytest.fixture
def test_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS crews (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            chief_of_staff_id TEXT NOT NULL,
            linked_repo_path TEXT,
            workspace_dir TEXT NOT NULL,
            allowed_plugins TEXT DEFAULT '[]',
            status TEXT DEFAULT 'active',
            domain_type TEXT DEFAULT 'SOFTWARE_ENGINEERING',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS crew_members (
            id TEXT PRIMARY KEY,
            crew_id TEXT NOT NULL,
            employee_id TEXT NOT NULL,
            role_in_crew TEXT NOT NULL,
            priority_order INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE,
            UNIQUE(crew_id, employee_id)
        );
        CREATE TABLE IF NOT EXISTS team_messages (
            id TEXT PRIMARY KEY,
            crew_id TEXT NOT NULL,
            sender_type TEXT NOT NULL,
            sender_id TEXT,
            sender_name TEXT NOT NULL,
            recipient_type TEXT DEFAULT 'all',
            recipient_id TEXT,
            message_type TEXT DEFAULT 'text',
            content TEXT NOT NULL,
            metadata TEXT DEFAULT '{}',
            reply_to_id TEXT,
            goal_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS action_approvals (
            id TEXT PRIMARY KEY,
            crew_id TEXT NOT NULL,
            requesting_agent_id TEXT NOT NULL,
            action_type TEXT NOT NULL,
            action_payload TEXT NOT NULL,
            risk_level TEXT DEFAULT 'medium',
            status TEXT DEFAULT 'pending',
            resolved_by TEXT,
            resolution_comment TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            goal_id TEXT,
            FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE
        );
    """)
    conn.commit()
    yield conn
    conn.close()

def test_crew_repo_lifecycle(test_db):
    repo = CrewRepository(db_conn=test_db)
    crew = repo.create_crew(
        name="Engineering Crew",
        chief_of_staff_id="emp_projects_manager_01",
        linked_repo_path="/workspace/app"
    )
    assert crew["name"] == "Engineering Crew"
    assert crew["chief_of_staff_id"] == "emp_projects_manager_01"

    # Add member
    member = repo.add_crew_member(crew["id"], "emp_senior_dev_01", "specialist")
    assert member["employee_id"] == "emp_senior_dev_01"
    members = repo.get_crew_members(crew["id"])
    assert len(members) == 1

    # Team message
    msg = repo.create_team_message(
        crew_id=crew["id"],
        sender_type="agent",
        sender_id="emp_senior_dev_01",
        sender_name="Senior Developer",
        content="Hello crew!"
    )
    assert msg["content"] == "Hello crew!"
    messages = repo.get_team_messages(crew["id"])
    assert len(messages) == 1

    # Action approval
    approval = repo.create_action_approval(
        crew_id=crew["id"],
        requesting_agent_id="emp_senior_dev_01",
        action_type="git_push",
        action_payload={"branch": "main"}
    )
    assert approval["status"] == "pending"

    resolved = repo.resolve_action_approval(
        approval_id=approval["id"],
        status="approved",
        resolved_by="user",
        comment="LGTM"
    )
    assert resolved["status"] == "approved"

    # Remove member
    deleted = repo.remove_crew_member(crew["id"], member["id"])
    assert deleted is True
    members_after = repo.get_crew_members(crew["id"])
    assert len(members_after) == 0

    # Delete crew
    crew_deleted = repo.delete_crew(crew["id"])
    assert crew_deleted is True
    assert repo.get_crew(crew["id"]) is None
