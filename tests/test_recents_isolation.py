import pytest
import json


def test_crew_goals_isolation_excludes_chat_delegated_goals(memory_db_path, client):
    # Insert crew for foreign key constraint
    conn = memory_db_path.get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR IGNORE INTO crews (id, name, chief_of_staff_id, workspace_dir)
        VALUES ('crew_test_iso', 'Squad Test Iso', 'cos1', '/tmp/squad_test_iso')
    """)
    conn.commit()
    conn.close()

    repo = memory_db_path.crew_goal_repo

    # 1. Direct team workspace goal
    repo.create_goal(
        crew_id="crew_test_iso",
        title="Direct Team Mission",
        raw_prompt="Direct prompt from team workspace",
        metadata={"source": "warroom"}
    )

    # 2. Chatbot "Default" delegated goal
    repo.create_goal(
        crew_id="crew_test_iso",
        title="Chatbot Delegated Mission",
        raw_prompt="Prompt delegated from Default Chatbot",
        metadata={"is_chat_delegated": True, "source": "chat", "origin_agent": "default"}
    )

    # list_goals_for_crew with exclude_chat_delegated=True
    direct_goals = repo.list_goals_for_crew("crew_test_iso", exclude_chat_delegated=True)
    direct_titles = [g["title"] for g in direct_goals]
    assert "Direct Team Mission" in direct_titles
    assert "Chatbot Delegated Mission" not in direct_titles

    # list_goals_for_crew with exclude_chat_delegated=False
    all_goals = repo.list_goals_for_crew("crew_test_iso", exclude_chat_delegated=False)
    all_titles = [g["title"] for g in all_goals]
    assert "Direct Team Mission" in all_titles
    assert "Chatbot Delegated Mission" in all_titles

    # Verify via API endpoint /api/v1/crews/{crew_id}/goals
    res = client.get("/api/v1/crews/crew_test_iso/goals?exclude_chat=true")
    assert res.status_code == 200
    api_titles = [g["title"] for g in res.json()]
    assert "Direct Team Mission" in api_titles
    assert "Chatbot Delegated Mission" not in api_titles


def test_workflow_runs_isolation_excludes_chat_runs(memory_db_path, client):
    # Insert direct workflow run and chat workflow run into workflow_node_results
    conn = memory_db_path.get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO workflow_node_results (crew_id, node_id, run_id, status, result, updated_at)
        VALUES 
            ('wf_test_iso', 'node_1', 'direct_run_999', 'done', 'Success direct', CURRENT_TIMESTAMP),
            ('wf_test_iso', 'node_1', 'chat_wf_run_888', 'done', 'Success chat', CURRENT_TIMESTAMP)
    """)
    conn.commit()
    conn.close()

    # Query /api/workflows/{crew_id}/runs
    res = client.get("/api/workflows/wf_test_iso/runs")
    assert res.status_code == 200
    runs = res.json().get("runs", [])
    run_ids = [r["run_id"] for r in runs]

    assert "direct_run_999" in run_ids
    assert "chat_wf_run_888" not in run_ids
