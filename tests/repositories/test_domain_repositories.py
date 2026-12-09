import pytest
from src.database.connection import DatabaseConnectionManager
from src.database.migrations.schema import init_all_tables
from src.repositories.agent_repo import AgentRepository
from src.repositories.session_repo import SessionRepository
from src.repositories.space_repo import SpaceRepository
from src.repositories.kanban_repo import KanbanRepository
from src.repositories.automation_repo import AutomationRepository
from src.repositories.knowledge_repo import KnowledgeRepository

@pytest.fixture
def conn_mgr(tmp_path):
    db_file = str(tmp_path / "repo_test.db")
    mgr = DatabaseConnectionManager(db_file)
    conn = mgr.get_connection()
    init_all_tables(conn)
    conn.close()
    return mgr

def test_agent_repo_full_crud(conn_mgr):
    repo = AgentRepository(conn_mgr)
    repo.create_profile(
        name="TestBot", provider="OpenAI", model="gpt-4o",
        llm_timeout=30, auto_resume=True, max_auto_resumes=3, is_chat_enabled=True
    )
    profiles = repo.get_profiles(include_tests=True)
    p = next((x for x in profiles if x["name"] == "TestBot"), None)
    assert p is not None
    assert p["llm_timeout"] == 30
    assert p["is_chat_enabled"] == 1 or p["is_chat_enabled"] is True

    repo.toggle_profile_chat("TestBot", False)
    assert repo.get_profile_by_name("TestBot")["is_chat_enabled"] == 0

def test_session_repo_full_crud(conn_mgr):
    repo = SessionRepository(conn_mgr)
    session = repo.create_session("sess-1", title="Title 1", profile_name="default")
    assert session["session_id"] == "sess-1"
    
    msg_id = repo.add_message("sess-1", role="user", content="Hello world")
    assert msg_id is not None
    history = repo.get_session_history("sess-1")
    assert len(history) == 1
    assert history[0]["content"] == "Hello world"

def test_space_repo_full_crud(conn_mgr):
    repo = SpaceRepository(conn_mgr)
    space = repo.create_space("space-1", name="Engineering Space")
    assert space["name"] == "Engineering Space"
    page = repo.create_page("p-1", space_id="space-1", title="Doc 1", content="Hello doc")
    assert page["title"] == "Doc 1"

def test_kanban_repo_full_crud(conn_mgr):
    repo = KanbanRepository(conn_mgr)
    proj = repo.create_project("Project Alpha", "Description")
    assert proj["title"] == "Project Alpha" or proj["name"] == "Project Alpha"
    task_id = repo.add_task(title="Task 1", project_id=proj["id"], status="todo")
    assert task_id is not None
    tasks = repo.get_tasks_by_status("todo")
    assert any(t["id"] == task_id for t in tasks)

def test_automation_repo_full_crud(conn_mgr):
    repo = AutomationRepository(conn_mgr)
    task_id = repo.add_cron_task(title="Daily Sync", cron_expression="0 9 * * *")
    assert task_id is not None
    tasks = repo.get_all_cron_tasks()
    assert any(t["id"] == task_id for t in tasks)

def test_knowledge_repo_full_crud(conn_mgr):
    repo = KnowledgeRepository(conn_mgr)
    res = repo.save_knowledge("Python", "Programming language", category="tech")
    assert res is not None
    facts = repo.query_knowledge(category="tech")
    assert any(f["key"] == "Python" for f in facts)
