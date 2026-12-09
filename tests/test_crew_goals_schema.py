import sqlite3
import pytest
from src.database.migrations.schema import init_all_tables

def test_crew_goals_table_and_columns_exist():
    conn = sqlite3.connect(":memory:")
    init_all_tables(conn)
    cursor = conn.cursor()
    
    # Verify crew_goals table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='crew_goals'")
    assert cursor.fetchone() is not None, "crew_goals table was not created"
    
    # Verify columns in crew_goals
    cursor.execute("PRAGMA table_info(crew_goals)")
    cols = {row[1] for row in cursor.fetchall()}
    for expected in [
        "id", "crew_id", "title", "raw_prompt", "status", 
        "progress_percentage", "active_agent_id", "created_at", 
        "updated_at", "completed_at", "metadata"
    ]:
        assert expected in cols, f"Column {expected} missing in crew_goals"
        
    # Verify goal_id exists in team_messages and action_approvals
    cursor.execute("PRAGMA table_info(team_messages)")
    msg_cols = {row[1] for row in cursor.fetchall()}
    assert "goal_id" in msg_cols, "goal_id missing in team_messages"

    cursor.execute("PRAGMA table_info(action_approvals)")
    app_cols = {row[1] for row in cursor.fetchall()}
    assert "goal_id" in app_cols, "goal_id missing in action_approvals"
    conn.close()
