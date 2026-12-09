import pytest
from langchain_core.tools import BaseTool

@pytest.mark.anyio
async def test_delegate_team_goal(monkeypatch):
    async def mock_create_goal(crew_id, title, description):
        return {
            "goal_id": "goal_test_99",
            "crew_id": crew_id,
            "title": title,
            "status": "DECOMPOSED",
            "tasks_count": 3
        }

    from src.agents.collaboration import goal_delegator
    monkeypatch.setattr(goal_delegator, "_create_crew_goal", mock_create_goal)

    receipt = await goal_delegator.delegate_team_goal(
        objective="Thiết kế kiến trúc OAuth2",
        crew_id="software_crew"
    )
    assert receipt["action"] == "TEAM_DELEGATION"
    assert receipt["goal_id"] == "goal_test_99"
    assert receipt["crew_id"] == "software_crew"
    assert "warroom_url" in receipt
    assert receipt["warroom_url"] == "/?tab=warroom&goal_id=goal_test_99"
    assert receipt["status"] == "ASSIGNED"
    assert "objective" in receipt
    assert "Thiết kế kiến trúc OAuth2" in receipt["message"]

@pytest.mark.anyio
async def test_delegate_team_goal_default_crew(monkeypatch):
    captured_crew = None
    async def mock_create_goal(crew_id, title, description):
        nonlocal captured_crew
        captured_crew = crew_id
        return {
            "id": "goal_def_123",
            "crew_id": crew_id,
            "title": title,
            "status": "in_progress"
        }

    from src.agents.collaboration import goal_delegator
    monkeypatch.setattr(goal_delegator, "_create_crew_goal", mock_create_goal)

    receipt = await goal_delegator.delegate_team_goal(
        objective="Xây dựng module thanh toán"
    )
    assert captured_crew in ("software_crew", "crew_default")
    assert receipt["crew_id"] in ("software_crew", "crew_default")
    assert receipt["goal_id"] == "goal_def_123"
    assert receipt["action"] == "TEAM_DELEGATION"
    assert receipt["status"] == "ASSIGNED"

@pytest.mark.anyio
async def test_delegate_team_goal_error_fallback(monkeypatch):
    async def mock_create_goal_fail(crew_id, title, description):
        raise RuntimeError("Database connection timed out")

    from src.agents.collaboration import goal_delegator
    monkeypatch.setattr(goal_delegator, "_create_crew_goal", mock_create_goal_fail)

    receipt = await goal_delegator.delegate_team_goal(
        objective="Nhiệm vụ lỗi",
        crew_id="ops_crew"
    )
    assert receipt["action"] == "TEAM_DELEGATION"
    assert receipt["crew_id"] == "ops_crew"
    assert receipt["goal_id"].startswith("goal_")
    assert receipt["status"] == "ASSIGNED"
    assert "warroom_url" in receipt

@pytest.mark.anyio
async def test_delegate_goal_to_team_tool(monkeypatch):
    async def mock_create_goal(crew_id, title, description):
        return {
            "goal_id": "goal_tool_777",
            "crew_id": crew_id,
            "title": title,
            "status": "ASSIGNED"
        }

    from src.agents.collaboration import goal_delegator
    monkeypatch.setattr(goal_delegator, "_create_crew_goal", mock_create_goal)

    res = await goal_delegator.delegate_goal_to_team.ainvoke({
        "objective": "Kiểm thử tải hệ thống",
        "crew_id": "qa_crew"
    })

    assert isinstance(res, dict)
    assert res["action"] == "TEAM_DELEGATION"
    assert res["goal_id"] == "goal_tool_777"
    assert res["crew_id"] == "qa_crew"
    assert res["status"] == "ASSIGNED"
    assert res["warroom_url"] == "/?tab=warroom&goal_id=goal_tool_777"

def test_get_team_delegation_tools():
    from src.agents.collaboration.goal_delegator import get_team_delegation_tools, delegate_goal_to_team
    tools = get_team_delegation_tools()
    assert isinstance(tools, list)
    assert len(tools) >= 1
    assert all(isinstance(t, BaseTool) for t in tools)
    tool_names = [t.name for t in tools]
    assert "delegate_goal_to_team" in tool_names
    assert delegate_goal_to_team in tools
