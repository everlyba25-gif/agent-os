"""
Tests for Pillar 5: Advanced Autonomy & AI Company Capabilities
Validates:
  1. Custom Collaboration Pattern Builder and Topological Cycle Detection
  2. Pattern JSON Import/Export Serialization
  3. Git Integration and PR Description Generation Tools
  4. Time-Travel Checkpoint Snapshotting and Rollback Engine
  5. Multi-Tier Token Quota and Real-Time USD Cost Estimation
  6. Dynamic Skill/Plugin Registry Discovery and Hot-Reloading
"""

import json
import pytest
from fastapi.testclient import TestClient

from src.agents.autonomy import (
    validate_collaboration_graph,
    export_pattern_to_json,
    import_pattern_from_json,
    GraphValidationError
)
from src.api.tools.git_tools import git_generate_pr_summary
from src.agents.checkpoint_engine import (
    save_checkpoint,
    get_task_checkpoints,
    rewind_task_to_checkpoint
)
from src.agents.governor import (
    calculate_token_cost,
    check_multi_tier_quota,
    get_cost_and_usage_metrics
)
from src.skills.registry import (
    discover_skills_on_disk,
    reload_skills_and_clear_cache,
    list_plugins_catalog
)
import src.memory.db as db_module


def test_collaboration_graph_validation_and_cycle_detection():
    """Verifies graph topology validation, ensuring valid DAGs pass and cyclic graphs fail."""
    # 1. Valid DAG (A -> B -> C)
    valid_dag = {
        "nodes": [
            {"id": "node_pm", "title": "Spec Design", "role": "emp_lead_pm"},
            {"id": "node_dev", "title": "Implementation", "role": "emp_lead_dev"},
            {"id": "node_qa", "title": "QA Testing", "role": "emp_lead_qa"}
        ],
        "edges": [
            {"from": "node_pm", "to": "node_dev"},
            {"from": "node_dev", "to": "node_qa"}
        ]
    }
    is_valid, err = validate_collaboration_graph(valid_dag)
    assert is_valid is True
    assert err is None

    # 2. Cyclic Graph (A -> B -> C -> A)
    cyclic_graph = {
        "nodes": [
            {"id": "A", "title": "Node A"},
            {"id": "B", "title": "Node B"},
            {"id": "C", "title": "Node C"}
        ],
        "edges": [
            {"from": "A", "to": "B"},
            {"from": "B", "to": "C"},
            {"from": "C", "to": "A"}
        ]
    }
    is_valid, err = validate_collaboration_graph(cyclic_graph)
    assert is_valid is False
    assert "cycle" in err.lower()

    # 3. Invalid Edge Reference
    invalid_edge_graph = {
        "nodes": [{"id": "A"}],
        "edges": [{"from": "A", "to": "NON_EXISTENT_NODE"}]
    }
    is_valid, err = validate_collaboration_graph(invalid_edge_graph)
    assert is_valid is False
    assert "does not exist" in err.lower()


def test_pattern_export_and_import_json():
    """Verifies exporting and importing pattern JSON definitions."""
    sample_pattern = {
        "id": "pat_fullstack_v1",
        "name": "Fullstack Microservice Pattern",
        "description": "Standard PM -> Dev -> QA -> Security pattern",
        "category": "Development",
        "graph_definition": {
            "nodes": [
                {"id": "n1", "title": "PRD Spec"},
                {"id": "n2", "title": "API Backend"}
            ],
            "edges": [
                {"from": "n1", "to": "n2"}
            ]
        }
    }

    # Export
    json_str = export_pattern_to_json(sample_pattern)
    assert "Fullstack Microservice Pattern" in json_str

    # Import
    imported = import_pattern_from_json(json_str)
    assert imported["id"] == "pat_fullstack_v1"
    assert imported["name"] == "Fullstack Microservice Pattern"
    assert len(imported["graph_definition"]["nodes"]) == 2


def test_git_pr_summary_generation():
    """Verifies Pull Request Markdown description generation."""
    conn = db_module.memory_db.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO kanban_tasks (title, description, status) VALUES ('Implement OAuth2 Flow', 'Add Google and GitHub OAuth', 'in_progress')"
    )
    task_id = cursor.lastrowid
    conn.commit()
    conn.close()

    summary_md = git_generate_pr_summary.invoke({"task_id": task_id, "base_branch": "main"})
    assert f"Pull Request: Implement OAuth2 Flow" in summary_md
    assert f"#{task_id}" in summary_md
    assert "Verification Checklist" in summary_md


def test_time_travel_checkpoint_save_and_rollback():
    """Verifies state checkpoint snapshotting and time-travel rollback capability."""
    conn = db_module.memory_db.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO kanban_tasks (title, description, status) VALUES ('Refactor DB Layer', 'Migrate to Async Engine', 'running')"
    )
    task_id = cursor.lastrowid
    conn.commit()
    conn.close()

    # 1. Save 2 checkpoints
    cp1_id = save_checkpoint(task_id, "step_1_schema", {"tables_created": ["users", "tasks"]})
    cp2_id = save_checkpoint(task_id, "step_2_migration", {"rows_migrated": 500})

    cps = get_task_checkpoints(task_id)
    assert len(cps) == 2
    assert cps[0]["id"] == cp1_id
    assert cps[1]["id"] == cp2_id

    # 2. Rewind to checkpoint 1
    res = rewind_task_to_checkpoint(task_id, cp1_id)
    assert res["status"] == "success"
    assert res["restored_checkpoint_id"] == cp1_id
    assert res["restored_state"]["tables_created"] == ["users", "tasks"]

    # 3. Verify task status reset to ready and trailing checkpoint removed
    task = db_module.memory_db.get_task_by_id(task_id)
    assert task["status"] == "ready"

    remaining_cps = get_task_checkpoints(task_id)
    assert len(remaining_cps) == 1
    assert remaining_cps[0]["id"] == cp1_id


def test_multi_tier_token_quota_and_cost_calculation(client: TestClient):
    """Verifies token pricing in USD and multi-tier quota enforcement."""
    # 1. Pricing calculation
    cost_sonnet = calculate_token_cost(100_000, 20_000, "claude-3-5-sonnet")
    # (100k / 1M * $3) + (20k / 1M * $15) = $0.30 + $0.30 = $0.60
    assert cost_sonnet == 0.60

    cost_deepseek = calculate_token_cost(1_000_000, 1_000_000, "deepseek-v3")
    # $0.14 + $0.28 = $0.42
    assert cost_deepseek == 0.42

    # 2. Multi-tier quota
    allowed, err, stats = check_multi_tier_quota("emp_lead_pm", requested_tokens=5000)
    assert allowed is True
    assert err is None

    rejected, err, stats = check_multi_tier_quota("emp_lead_pm", requested_tokens=9999999)
    assert rejected is False
    assert "exceeds" in err.lower()

    # 3. Cost analytics API endpoint
    res = client.get("/api/v1/metrics/costs")
    assert res.status_code == 200
    data = res.json()
    assert "total_cost_usd" in data
    assert "pricing_catalog" in data


def test_skill_registry_discovery_and_hot_reload(client: TestClient):
    """Verifies scanning disk for skills, reloading, and plugin listing API."""
    skills = discover_skills_on_disk()
    assert len(skills) > 0
    assert any("whisper" in s["name"].lower() or "video" in s["name"].lower() or "tts" in s["name"].lower() for s in skills)

    reload_res = reload_skills_and_clear_cache()
    assert reload_res["status"] == "success"
    assert reload_res["reloaded_count"] >= len(skills)

    plugins = list_plugins_catalog()
    assert len(plugins) >= len(skills)

    # Test API endpoint
    res = client.get("/api/v1/skills/plugins")
    assert res.status_code == 200
    assert "plugins" in res.json()
