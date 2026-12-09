import inspect
from src.memory.db import MemoryDB, memory_db

def test_memory_db_facade_line_count():
    with open("src/memory/db.py", "r", encoding="utf-8") as f:
        lines = f.readlines()
    assert len(lines) <= 450, f"db.py must be <= 450 lines, currently {len(lines)}"

def test_memory_db_facade_has_all_expected_methods():
    expected_methods = [
        "get_connection", "connection_scope", "close",
        "get_profiles", "get_active_profile", "set_active_profile", "create_profile", "update_profile", "delete_profile", "toggle_profile_chat",
        "get_employees", "get_employee", "save_employee", "delete_employee",
        "create_session", "create_chat_session", "get_session", "get_chat_sessions", "get_all_sessions", "update_session_metadata", "delete_session",
        "add_message", "get_session_history", "delete_message",
        "create_space", "get_spaces", "get_space", "create_space_page", "get_space_pages",
        "add_kanban_task", "update_task_status", "get_tasks_by_status",
        "add_cron_task", "update_cron_task", "get_cron_task", "get_all_cron_tasks", "add_cron_run",
        "get_workflow", "save_workflow", "delete_workflow"
    ]
    for method_name in expected_methods:
        assert hasattr(memory_db, method_name), f"Missing method on facade: {method_name}"
        assert callable(getattr(memory_db, method_name)), f"Method {method_name} must be callable"

def test_memory_db_facade_delegates_profiles_correctly():
    profiles = memory_db.get_profiles(include_tests=True)
    assert isinstance(profiles, list)
    active = memory_db.get_active_profile()
    assert active is None or isinstance(active, dict)
