import pytest
import uuid
from fastapi.testclient import TestClient
from src.api.main import app
from src.memory.db import memory_db

def test_feature_ai_decompose_and_commit(client, isolate_db):
    uid = uuid.uuid4().hex[:6]
    conn = isolate_db.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO kanban_projects (name, description, category) VALUES (?, 'Desc', 'company')", (f"Test Project {uid}",))
        project_id = cursor.lastrowid
        cursor.execute("INSERT INTO project_phases (project_id, name, order_index) VALUES (?, 'Phase 1', 1)", (project_id,))
        phase_id = cursor.lastrowid
        cursor.execute("INSERT INTO project_features (project_id, phase_id, name, description) VALUES (?, ?, 'Google OAuth Login', 'Secure Google OAuth authentication')", (project_id, phase_id))
        feature_id = cursor.lastrowid
        conn.commit()
    finally:
        conn.close()

    # 1. Call AI Decompose endpoint
    res = client.post(f"/api/v1/kanban/features/{feature_id}/ai-decompose")
    print("DEBUG RESPONSE:", res.status_code, res.json(), "FEATURE_ID:", feature_id)
    assert res.status_code == 200
    data = res.json()
    staged = data.get("staged_tasks", [])
    assert len(staged) >= 2
    # Verify that assignees are matched to bot templates (not empty/null)
    for t in staged:
        assert t.get("assigned_template_id") in ["senior_developer", "qa_security_reviewer", "figma_bro", "writing_bot", "researcher"]

    # 2. Commit the tasks after human inspection
    commit_payload = {
        "tasks": staged
    }
    commit_res = client.post(f"/api/v1/kanban/features/{feature_id}/commit-tasks", json=commit_payload)
    assert commit_res.status_code == 200
    commit_data = commit_res.json()
    assert commit_data.get("tasks_created_count") == len(staged)
