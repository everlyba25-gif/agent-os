"""Tests for dual Kanban system (Personal vs AI Company categories), task constraints, and directory path conventions."""

import os
import json
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from src.memory.db import memory_db
from src.api.main import app
from src.utils.file_naming import (
    ensure_kanban_temp_dir,
    get_kanban_temp_with_date,
    resolve_temp_path,
    ensure_date_subfolder_exists,
    ensure_cron_temp_dir,
    ensure_workflow_temp_dir,
)
from src.agents.kanban import (
    KanbanTaskExecutor,
    get_kanban_execution_subfolder,
    build_kanban_subfolder_instruction,
)
from src.agents.harness import (
    _enforce_temp_path,
    execution_subfolder,
    get_write_file_tool,
    get_terminal_tool,
)

class TestDualKanbanProjectCategoryDB:
    """Test Database level category isolation between Personal and AI Company projects."""

    def test_create_and_fetch_projects_by_category(self):
        """Test creating projects with personal and company categories and fetching them separately."""
        import uuid
        p_name = f"P-DB-{uuid.uuid4().hex[:6]}"
        c_name = f"C-DB-{uuid.uuid4().hex[:6]}"

        conn = memory_db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO kanban_projects (name, description, category) VALUES (?, ?, ?)",
            (p_name, "Personal tasks project", "personal")
        )
        personal_id = cursor.lastrowid

        cursor.execute(
            "INSERT INTO kanban_projects (name, description, category) VALUES (?, ?, ?)",
            (c_name, "Company tasks project", "company")
        )
        company_id = cursor.lastrowid
        conn.commit()

        # Query Personal projects
        cursor.execute("SELECT id FROM kanban_projects WHERE category = 'personal'")
        personal_ids = [r[0] for r in cursor.fetchall()]
        assert personal_id in personal_ids
        assert company_id not in personal_ids

        # Query Company projects
        cursor.execute("SELECT id FROM kanban_projects WHERE category = 'company'")
        company_ids = [r[0] for r in cursor.fetchall()]
        assert company_id in company_ids
        assert personal_id not in company_ids
        conn.close()

    def test_demo_project_category_is_personal(self):
        """Verify that default Demo project (ID 16 if exists) or personal projects are correctly categorized."""
        conn = memory_db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT category FROM kanban_projects WHERE name = 'Demo'")
        row = cursor.fetchone()
        if not row:
            cursor.execute("INSERT INTO kanban_projects (id, name, category) VALUES (16, 'Demo', 'personal')")
            conn.commit()
            cursor.execute("SELECT category FROM kanban_projects WHERE name = 'Demo'")
            row = cursor.fetchone()
        conn.close()
        assert row is not None
        assert row[0] == "personal"


class TestDualKanbanAPIEndpoints:
    """Test API level filtering and creation of Personal vs AI Company projects and tasks."""

    def test_api_get_projects_filtered_by_category(self, client):
        """Test GET /kanban/projects?category=personal vs company."""
        # Create via API
        resp_p = client.post("/kanban/projects", json={"name": "API P-Project", "category": "personal"})
        assert resp_p.status_code == 200
        p_id = resp_p.json()["id"]

        resp_c = client.post("/kanban/projects", json={"name": "API C-Project", "category": "company"})
        assert resp_c.status_code == 200
        c_id = resp_c.json()["id"]

        # Fetch personal
        resp_p_list = client.get("/kanban/projects?category=personal")
        assert resp_p_list.status_code == 200
        p_items = resp_p_list.json().get("projects", [])
        p_ids = [p["id"] for p in p_items]
        assert p_id in p_ids
        assert c_id not in p_ids

        # Fetch company
        resp_c_list = client.get("/kanban/projects?category=company")
        assert resp_c_list.status_code == 200
        c_items = resp_c_list.json().get("projects", [])
        c_ids = [c["id"] for c in c_items]
        assert c_id in c_ids
        assert p_id not in c_ids

    def test_api_task_creation_personal_vs_company(self, client):
        """Test task creation for Personal (no feature required) vs Company (feature auto-assigned/created)."""
        # Create Personal project
        resp_p = client.post("/kanban/projects", json={"name": "API Personal Test", "category": "personal"})
        p_id = resp_p.json()["id"]

        # Create Task for Personal project
        resp_p_task = client.post("/kanban/tasks", json={
            "title": "Personal Task",
            "project_id": p_id,
        })
        assert resp_p_task.status_code == 200
        p_task_data = resp_p_task.json()
        assert p_task_data["project_id"] == p_id
        assert p_task_data.get("feature_id") is None

        # Create Company project
        resp_c = client.post("/kanban/projects", json={"name": "API Company Test", "category": "company"})
        c_id = resp_c.json()["id"]

        # Create Task for Company project without feature_id -> auto-creates/assigns feature_id
        resp_c_task = client.post("/kanban/tasks", json={
            "title": "Company Task",
            "project_id": c_id,
        })
        assert resp_c_task.status_code == 200
        c_task_data = resp_c_task.json()
        assert c_task_data["project_id"] == c_id
        assert c_task_data.get("feature_id") is not None
        assert isinstance(c_task_data["feature_id"], int)


class TestDualKanbanDirectoryConventions:
    """Test directory path generation and enforcement for Personal vs AI Company Kanban."""

    def test_personal_kanban_directory_format(self):
        """Personal Kanban file output format MUST be: temp/kanban/{project_id}/task_{task_id}"""
        project_id = 16
        task_id = 29

        # Test helper function
        subfolder = get_kanban_execution_subfolder(task_id=task_id, project_id=project_id, is_company=False)
        assert subfolder == f"kanban/{project_id}/task_{task_id}"

        # Test path generation
        temp_dir = ensure_kanban_temp_dir(project_id=project_id, task_id=task_id, is_company=False)
        assert str(temp_dir).endswith(f"temp/kanban/{project_id}/task_{task_id}")

        # Test instruction prompt
        instruction = build_kanban_subfolder_instruction(task_id=task_id, project_id=project_id, is_company=False)
        assert f"temp/kanban/{project_id}/task_{task_id}" in instruction

    def test_company_kanban_directory_format(self):
        """AI Company Kanban file output format MUST be: temp/kanbancorp/{project_id}/feature_{feature_id} (using integer ID)"""
        project_id = 16
        task_id = 29
        feature_id = 5

        # Test helper function
        subfolder = get_kanban_execution_subfolder(
            task_id=task_id, project_id=project_id, feature_id=feature_id, is_company=True
        )
        assert subfolder == f"kanbancorp/{project_id}/feature_{feature_id}"

        # Test path generation
        temp_dir = ensure_kanban_temp_dir(
            project_id=project_id, task_id=task_id, feature_id=feature_id, is_company=True
        )
        assert str(temp_dir).endswith(f"temp/kanbancorp/{project_id}/feature_{feature_id}")

        # Test instruction prompt
        instruction = build_kanban_subfolder_instruction(
            task_id=task_id, project_id=project_id, feature_id=feature_id, is_company=True
        )
        assert f"temp/kanbancorp/{project_id}/feature_{feature_id}" in instruction

    def test_harness_enforce_temp_path_for_both_subfolders(self):
        """Test _enforce_temp_path correctly handles kanban/ and kanbancorp/ active execution subfolders."""
        # 1. Personal Kanban context
        token_p = execution_subfolder.set("kanban/16/task_29")
        try:
            path_p = _enforce_temp_path("result_personal.json")
            assert f"temp/kanban/16/task_29/result_personal.json" in path_p.replace("\\", "/")
        finally:
            execution_subfolder.set("")

        # 2. Company Kanban context
        token_c = execution_subfolder.set("kanbancorp/16/feature_5")
        try:
            path_c = _enforce_temp_path("result_corp.json")
            assert f"temp/kanbancorp/16/feature_5/result_corp.json" in path_c.replace("\\", "/")
        finally:
            execution_subfolder.set("")

    def test_preservation_of_other_subsystem_directories(self):
        """Ensure cron, workflow, and profile directory conventions remain untouched."""
        cron_dir = ensure_cron_temp_dir(cron_id=12)
        assert str(cron_dir).endswith("temp/crons/cron_12")

        wf_dir = ensure_workflow_temp_dir(workflow_id="wf_abc")
        assert str(wf_dir).endswith("temp/workflows/workflow_wf_abc")


class TestKanbanTaskExecutorIsolation:
    """Test KanbanTaskExecutor initialization and subfolder context for Personal vs Company tasks."""

    def test_executor_subfolder_personal_task(self):
        """Executor for personal task uses temp/kanban/{project_id}/task_{task_id}."""
        task = {
            "id": 101,
            "project_id": 16,
            "title": "Build Personal Agent UI",
            "description": "Create component",
            "feature_id": None
        }
        executor = KanbanTaskExecutor(task)
        assert executor.subfolder == "kanban/16/task_101"
        prompt = executor._build_input_prompt()
        assert "temp/kanban/16/task_101" in prompt

    def test_executor_subfolder_company_task(self):
        """Executor for AI company task uses temp/kanbancorp/{project_id}/feature_{feature_id}."""
        task = {
            "id": 102,
            "project_id": 16,
            "feature_id": 5,
            "title": "Implement Feature API",
            "description": "Create feature router",
        }
        executor = KanbanTaskExecutor(task)
        assert executor.subfolder == "kanbancorp/16/feature_5"
        prompt = executor._build_input_prompt()
        assert "temp/kanbancorp/16/feature_5" in prompt
