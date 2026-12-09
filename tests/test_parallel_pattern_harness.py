"""Tests for Parallel Execution Attributes, Fan-Out, Barrier Join, Harness Path Isolation, and Graph Loops."""

import json
import uuid
import pytest
from fastapi.testclient import TestClient

import src.memory.db as db_module
from src.api.main import app
from src.api.kanban_router import instantiate_pattern_tasks


class TestParallelExecutionAndBarrierJoin:
    """Test suite for Parallel Multi-Agent execution, Fan-out, and Barrier Join tasks."""

    def test_instantiate_parallel_pattern_tasks(self):
        """Test instantiating a pattern with a parallel step generates fan-out tasks and a Barrier Join task."""
        pattern_graph_def = {
          "nodes": [
            {
              "id": "step_specs",
              "title": "1. Soạn Specs",
              "assignee_id": "emp_researcher",
              "output_artifact": "specs.md"
            },
            {
              "id": "step_parallel_dev",
              "title": "2. Lập Trình Code",
              "execution_mode": "PARALLEL",
              "assignee_mode": "MULTI_AGENT",
              "parallel_assignees": ["emp_developer", "emp_qa"],
              "join_strategy": "BARRIER_JOIN",
              "output_artifact": "code_diff.md"
            },
            {
              "id": "step_qa",
              "title": "3. QA Kiểm Thử",
              "assignee_id": "emp_qa",
              "input_artifact": "code_diff.md",
              "output_artifact": "qa_report.md"
            }
          ],
          "edges": [
            {"from": "step_specs", "to": "step_parallel_dev", "condition": "ON_SUCCESS"},
            {"from": "step_parallel_dev", "to": "step_qa", "condition": "ON_SUCCESS"}
          ]
        }

        # Create dummy project and feature with unique name
        proj_name = f"Test Parallel Proj {uuid.uuid4().hex[:6]}"
        conn = db_module.memory_db.get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO kanban_projects (name, category) VALUES (?, 'company')", (proj_name,))
        project_id = cursor.lastrowid
        cursor.execute("INSERT INTO project_phases (project_id, name) VALUES (?, 'Phase 1')", (project_id,))
        phase_id = cursor.lastrowid
        cursor.execute("INSERT INTO project_features (project_id, phase_id, name) VALUES (?, ?, 'Feature Parallel')", (project_id, phase_id))
        feature_id = cursor.lastrowid
        conn.commit()
        conn.close()

        # Instantiate tasks
        tasks = instantiate_pattern_tasks(
            project_id=project_id,
            phase_id=phase_id,
            feature_id=feature_id,
            feature_name="Feature Parallel",
            pattern_graph_def=pattern_graph_def
        )

        assert len(tasks) >= 4  # 1 spec task + 2 parallel dev fan-out tasks + 1 barrier join task + 1 qa task

        # Verify fan-out tasks
        fanout_tasks = [t for t in tasks if t["node_id"] == "step_parallel_dev" and t["node_type"] != "BARRIER_JOIN"]
        assert len(fanout_tasks) == 2
        assignees = [t["assignee_id"] for t in fanout_tasks]
        assert "emp_developer" in assignees
        assert "emp_qa" in assignees

        # Verify Barrier Join task
        barrier_tasks = [t for t in tasks if t["node_id"] == "step_parallel_dev" and t["node_type"] == "BARRIER_JOIN"]
        assert len(barrier_tasks) == 1
        barrier_task_id = barrier_tasks[0]["task_id"]

        # Check DB for Barrier Join blocked_by_task_ids
        conn = db_module.memory_db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT blocked_by_task_ids FROM kanban_tasks WHERE id = ?", (barrier_task_id,))
        blocked_str = cursor.fetchone()[0]
        blocked_ids = json.loads(blocked_str)

        fanout_task_ids = [t["task_id"] for t in fanout_tasks]
        for f_id in fanout_task_ids:
            assert f_id in blocked_ids

        # Verify downstream QA task is blocked by Barrier Join task
        qa_tasks = [t for t in tasks if t["node_id"] == "step_qa"]
        assert len(qa_tasks) == 1
        qa_task_id = qa_tasks[0]["task_id"]

        cursor.execute("SELECT blocked_by_task_ids FROM kanban_tasks WHERE id = ?", (qa_task_id,))
        qa_blocked_str = cursor.fetchone()[0]
        qa_blocked_ids = json.loads(qa_blocked_str)
        assert barrier_task_id in qa_blocked_ids

        conn.close()

    def test_barrier_join_unblocking_flow(self, client):
        """Test that completing all parallel fan-out tasks unblocks the Barrier Join task and downstream steps."""
        proj_name = f"Proj Test Unblock {uuid.uuid4().hex[:6]}"
        conn = db_module.memory_db.get_connection()
        cursor = conn.cursor()

        # Create dummy tasks representing Parallel Fanout 1, Fanout 2, and Barrier Join
        cursor.execute("INSERT INTO kanban_projects (name, category) VALUES (?, 'company')", (proj_name,))
        p_id = cursor.lastrowid

        cursor.execute("INSERT INTO kanban_tasks (title, project_id, status) VALUES ('Fanout 1', ?, 'running')", (p_id,))
        t1 = cursor.lastrowid
        cursor.execute("INSERT INTO kanban_tasks (title, project_id, status) VALUES ('Fanout 2', ?, 'running')", (p_id,))
        t2 = cursor.lastrowid

        cursor.execute(
            "INSERT INTO kanban_tasks (title, project_id, status, node_type, blocked_by_task_ids) VALUES ('Barrier Join', ?, 'todo', 'BARRIER_JOIN', ?)",
            (p_id, json.dumps([t1, t2]))
        )
        t_join = cursor.lastrowid
        conn.commit()
        conn.close()

        # Mark t1 as done -> t_join should still be blocked by t2
        res1 = client.post(f"/kanban/tasks/{t1}/hand-off", json={"notes": "Fanout 1 complete"})
        assert res1.status_code == 200

        conn = db_module.memory_db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT blocked_by_task_ids, status FROM kanban_tasks WHERE id = ?", (t_join,))
        row1 = cursor.fetchone()
        assert t2 in json.loads(row1[0])
        assert row1[1] == 'todo'
        conn.close()

        # Mark t2 as done -> t_join should be unblocked and ready!
        res2 = client.post(f"/kanban/tasks/{t2}/hand-off", json={"notes": "Fanout 2 complete"})
        assert res2.status_code == 200

        conn = db_module.memory_db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT blocked_by_task_ids, status FROM kanban_tasks WHERE id = ?", (t_join,))
        row2 = cursor.fetchone()
        assert json.loads(row2[0]) == []
        assert row2[1] in ('ready', 'running')
        conn.close()
