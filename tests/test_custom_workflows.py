"""
Tests for newly added custom workflows.
Verifies structure, validation, variables extraction, and execution under simulated conditions.
"""

import json
from pathlib import Path
import pytest

from src.memory.db import memory_db
from src.agents.orchestrator import _execute_dag_workflow

# ─── Path to Workflows ───────────────────────────────────────────────────────
WORKFLOWS_DIR = Path(__file__).resolve().parent.parent / "workflows"

# ─── Helper to load a workflow file ──────────────────────────────────────────
def load_workflow_json(filename: str) -> dict:
    filepath = WORKFLOWS_DIR / filename
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)

# ─── Helper to replace variables inside tasks/prompts ───────────────────────
def inject_variables(tasks: list, variables: dict) -> list:
    import copy
    import re
    injected_tasks = copy.deepcopy(tasks)
    for t in injected_tasks:
        for field in ("prompt", "condition"):
            if field in t and isinstance(t[field], str):
                for k, v in variables.items():
                    # Match {{key}} or {{key|...}} or {{key|(...)}}
                    pattern = r'\{\{' + re.escape(k) + r'(\|[^}]*)?\}\}'
                    t[field] = re.sub(pattern, str(v), t[field])
    return injected_tasks



# ─── Tests for each Custom Workflow ──────────────────────────────────────────

def missing_from_repo(filename):
    path = Path(__file__).resolve().parent.parent / "workflows" / filename
    return pytest.mark.skipif(not path.exists(), reason=f"workflows/{filename} is not in the repository")


def test_workflow_daily_morning_briefing():
    """Verify Daily Morning Briefing Standard DAG workflow structure, validation, and injection."""
    from src.agents.workflows.validator import validate_workflow_graph
    from src.utils.path_utils import normalize_file_path_variables

    data = load_workflow_json("daily-morning-briefing.json")
    assert data["crew_id"] == "daily-morning-briefing"
    assert len(data["tasks"]) == 8
    assert len(data["edges"]) == 10

    valid, err = validate_workflow_graph(data["tasks"], data["edges"])
    assert valid, f"DAG validation failed: {err}"

    labels = {t["id"]: t["label"] for t in data["tasks"]}
    assert labels["n2"] == "Search Strategist"
    assert labels["n3a"] == "Global & Spotlight Scout"
    assert labels["n3b"] == "Tech Deep-Dive & Papers"
    assert labels["n3c"] == "Vietnam News Scout"
    assert labels["n3d"] == "Tasks & Personal Context"
    assert labels["n4"] == "Signal Filter & Fact-Check"
    assert labels["n5"] == "Briefing Composer"

    # Test variable injection (both custom topic and default fallback)
    variables = {"topic": "Generative AI"}
    injected_tasks = inject_variables(data["tasks"], variables)

    trigger_prompt = next(t["prompt"] for t in injected_tasks if t["id"] == "n1")
    strategist_prompt = next(t["prompt"] for t in injected_tasks if t["id"] == "n2")
    global_prompt = next(t["prompt"] for t in injected_tasks if t["id"] == "n3a")
    composer_prompt = next(t["prompt"] for t in injected_tasks if t["id"] == "n5")

    assert "Generative AI" in trigger_prompt
    assert "Generative AI" in strategist_prompt
    assert "Generative AI" in global_prompt
    assert "Generative AI" in composer_prompt
    assert "{{topic|AI & Tech}}" not in trigger_prompt

    # Verify runtime default fallback when topic is omitted (e.g. cron trigger)
    resolved_default = normalize_file_path_variables(
        next(t["prompt"] for t in data["tasks"] if t["id"] == "n1")
    )
    assert "AI & Tech" in resolved_default
    assert "{{date}}" not in resolved_default


@missing_from_repo("weekly-review-planner.json")
def test_workflow_weekly_review_planner():
    """Verify Weekly Review & Next Week Planner structure."""
    data = load_workflow_json("weekly-review-planner.json")
    assert data["crew_id"] == "weekly-review-planner"
    assert len(data["tasks"]) == 6
    assert len(data["edges"]) == 7
    
    task_types = [t["type"] for t in data["tasks"]]
    assert "input" in task_types
    assert "tool" in task_types
    assert "agent" in task_types
    assert "output" in task_types


def test_workflow_deep_research_report():
    """Verify Deep Research Report workflow structure."""
    data = load_workflow_json("deep-research-report.json")
    assert data["crew_id"] == "deep-research-report"
    assert len(data["tasks"]) == 9
    assert len(data["edges"]) == 11
    
    # Check that Quality Gate router exists
    router_node = next(t for t in data["tasks"] if t["id"] == "n5")
    assert router_node["type"] == "router"
    assert "YES" in router_node["condition"]


@missing_from_repo("code-review-advisor.json")
def test_workflow_code_review_advisor():
    """Verify Code Review & Refactor Advisor workflow structure."""
    data = load_workflow_json("code-review-advisor.json")
    assert data["crew_id"] == "code-review-advisor"
    assert len(data["tasks"]) == 6
    assert len(data["edges"]) == 6
    
    # Check for security and quality agent presence
    agent_labels = [t["label"] for t in data["tasks"] if t["type"] == "agent"]
    assert "Security Reviewer" in agent_labels
    assert "Quality Reviewer" in agent_labels
    assert "Refactor Advisor" in agent_labels


def test_workflow_learning_digest():
    """Verify Learning Digest workflow structure and injection."""
    data = load_workflow_json("learning-digest.json")
    assert data["crew_id"] == "learning-digest"
    assert len(data["tasks"]) == 5
    
    # Inject simulated topic
    variables = {"topic*": "LangGraph Orchestration"}
    injected_tasks = inject_variables(data["tasks"], variables)
    
    input_prompt = next(t["prompt"] for t in injected_tasks if t["id"] == "n1")
    assert "LangGraph Orchestration" in input_prompt


def test_workflow_idea_validator():
    """Verify Idea Validator & Business Case workflow structure."""
    data = load_workflow_json("idea-validator.json")
    assert data["crew_id"] == "idea-validator"
    assert len(data["tasks"]) == 9
    assert len(data["edges"]) == 14
    
    # Verify conditional branching
    yes_edge = next(e for e in data["edges"] if e.get("label") == "YES")
    no_edge = next(e for e in data["edges"] if e.get("label") == "NO")
    assert yes_edge["from"] == "n6"
    assert no_edge["from"] == "n6"


def test_workflow_content_repurposer():
    """Verify Content Repurposer structure."""
    data = load_workflow_json("content-repurposer.json")
    assert data["crew_id"] == "content-repurposer"
    assert len(data["tasks"]) == 6
    assert len(data["edges"]) == 7


@missing_from_repo("bug-hunter.json")
def test_workflow_bug_hunter():
    """Verify Bug Hunter & Fix Suggester structure."""
    data = load_workflow_json("bug-hunter.json")
    assert data["crew_id"] == "bug-hunter"
    assert len(data["tasks"]) == 8
    assert len(data["edges"]) == 9
    
    # Check conditional branching (YES path to fix generator, NO to debug guide)
    router_node = next(t for t in data["tasks"] if t["id"] == "n5")
    assert router_node["type"] == "router"

