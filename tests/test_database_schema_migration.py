import sqlite3
from src.database.migrations.schema import init_all_tables, seed_builtin_workflows

def test_init_all_tables_creates_required_schema(tmp_path):
    db_file = str(tmp_path / "test_schema.db")
    conn = sqlite3.connect(db_file)
    init_all_tables(conn)
    seed_builtin_workflows(conn)
    
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}
    
    expected_tables = {
        "agent_profiles", "ai_employees", "employee_routines",
        "chat_session_metadata", "sessions", "token_usage",
        "spaces", "space_pages", "space_page_revisions", "space_page_locks", "page_reviews",
        "kanban_projects", "kanban_categories", "kanban_tasks",
        "cron_tasks", "cron_runs", "workflows", "workflow_nodes",
        "knowledge_graph_nodes", "smart_notes", "collaboration_patterns"
    }
    for tbl in expected_tables:
        assert tbl in tables, f"Missing table: {tbl}"
    
    # Check execution & chat columns in agent_profiles
    cursor.execute("PRAGMA table_info(agent_profiles)")
    cols = {r[1] for r in cursor.fetchall()}
    for col in ["is_chat_enabled", "llm_timeout", "auto_resume", "max_auto_resumes"]:
        assert col in cols, f"Missing col {col} in agent_profiles"
        
    conn.close()
