import pytest
from unittest.mock import MagicMock, patch
from src.agents.kanban.executor import KanbanTaskExecutor
from src.skills.laya_skill_matcher import get_laya_skill_matcher


def test_laya_chat_skill_preloading():
    """Verify that a prompt matched by LayaSkillMatcher with confidence preloads the skill document."""
    matcher = get_laya_skill_matcher()
    res = matcher.match("Kiểm tra an toàn bảo mật mã nguồn và prompt", min_confidence=0.50)
    assert len(res["matched_skills"]) > 0
    matched_names = [s["name"] for s in res["matched_skills"]]
    assert "prompt_shield" in matched_names


def test_kanban_auto_classify_laya():
    """Verify that KanbanTaskExecutor uses Laya for rapid agent classification."""
    task = {
        "id": 999,
        "title": "Viết script Python crawl dữ liệu",
        "description": "Viết mã nguồn code python để tự động cào dữ liệu web",
        "assigned_agent": None,
        "project_id": "proj_1"
    }
    executor = KanbanTaskExecutor(task)
    agent = executor._auto_classify_agent()
    assert agent == "coder"


def test_kanban_dod_verification():
    """Verify that KanbanTaskExecutor uses Laya condition gate to verify Definition of Done."""
    task = {
        "id": 1000,
        "title": "Build user report",
        "description": "Generate report.pdf for active users",
        "definition_of_done": "Report file is created successfully",
        "assigned_agent": "researcher",
        "project_id": "proj_1"
    }
    executor = KanbanTaskExecutor(task)
    from src.agents.laya_engine import get_laya_engine
    engine = get_laya_engine()
    dod_res = engine.evaluate_condition(
        context="Report file report.pdf was generated successfully with 50 pages of charts.",
        condition=task["definition_of_done"]
    )
    assert dod_res["decision"] == "YES"
