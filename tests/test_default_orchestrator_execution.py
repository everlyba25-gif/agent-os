import pytest
from src.api.chat.execution import execute_agent_with_fallbacks

@pytest.mark.asyncio
async def test_legacy_agent_isolation(monkeypatch):
    """Bảo đảm các agent khác (e.g. book-writer) không bị ảnh hưởng bởi orchestrator của Default."""
    called_legacy = False
    
    async def mock_legacy(*args, **kwargs):
        nonlocal called_legacy
        called_legacy = True
        return {"response": "Legacy writer response", "status": "completed"}
        
    from src.api.chat import execution
    monkeypatch.setattr(execution, "execute_legacy_agent", mock_legacy)
    
    await execute_agent_with_fallbacks(
        session_id="test_sess",
        message="Hãy viết chương 4",
        chat_history=[],
        profile_override="Book-Writer"
    )
    assert called_legacy is True

@pytest.mark.asyncio
async def test_default_agent_routing(monkeypatch):
    """Bảo đảm agent 'default' được điều hướng qua execute_default_orchestrator."""
    called_default = False
    
    async def mock_default(*args, **kwargs):
        nonlocal called_default
        called_default = True
        return {"response": "Default orchestrator response", "status": "completed"}
        
    from src.api.chat import execution
    monkeypatch.setattr(execution, "execute_default_orchestrator", mock_default)
    
    await execute_agent_with_fallbacks(
        session_id="test_sess",
        message="Hỏi hệ thống",
        chat_history=[],
        profile_override="default"
    )
    assert called_default is True

@pytest.mark.asyncio
async def test_default_orchestrator_living_space_injection(monkeypatch):
    """Bảo đảm execute_default_orchestrator inject get_living_space_tools khi intent là LIVING_SPACE_MUTATION."""
    from src.api.chat import execution
    passed_tools = None

    async def mock_legacy(*args, **kwargs):
        nonlocal passed_tools
        passed_tools = kwargs.get("tools_override")
        return {"output": "Mock space ok", "status": "completed"}

    monkeypatch.setattr(execution, "execute_legacy_agent", mock_legacy)

    await execution.execute_default_orchestrator(
        session_id="test_space_sess",
        message="Hãy tạo trang 'Spec API' trong living space 'core-space'",
        chat_history=[]
    )

    assert passed_tools is not None
    tool_names = [getattr(t, "name", str(t)) for t in passed_tools]
    assert "create_living_page" in tool_names
    assert "propose_page_review" in tool_names
    assert "search_living_space" in tool_names

@pytest.mark.asyncio
async def test_default_orchestrator_workflow_injection(monkeypatch):
    """Bảo đảm execute_default_orchestrator inject workflow tools khi intent là EXECUTE_WORKFLOW."""
    from src.api.chat import execution
    from langchain_core.tools import tool

    @tool
    def mock_wf_tool():
        """Mock WF tool"""
        return "ok"

    monkeypatch.setattr("src.agents.workflows.tool_adapter.generate_workflow_tools", lambda: [mock_wf_tool])

    passed_tools = None

    async def mock_legacy(*args, **kwargs):
        nonlocal passed_tools
        passed_tools = kwargs.get("tools_override")
        return {"output": "Mock wf ok", "status": "completed"}

    monkeypatch.setattr(execution, "execute_legacy_agent", mock_legacy)

    await execution.execute_default_orchestrator(
        session_id="test_wf_sess",
        message="chạy workflow data_sync cho thư mục /tmp",
        chat_history=[]
    )

    assert passed_tools is not None
    tool_names = [getattr(t, "name", str(t)) for t in passed_tools]
    assert "mock_wf_tool" in tool_names

@pytest.mark.asyncio
async def test_default_orchestrator_team_delegation_injection(monkeypatch):
    """Bảo đảm execute_default_orchestrator xử lý DELEGATE_TEAM qua fast-path delegate_team_goal."""
    from src.api.chat import execution

    called_with = {}

    async def mock_delegate(objective: str, crew_id: str = "crew_default"):
        called_with["objective"] = objective
        called_with["crew_id"] = crew_id
        return {
            "status": "delegated",
            "crew_name": "Software Crew",
            "message": "Đã giao nhiệm vụ cho Software Crew",
        }

    monkeypatch.setattr("src.agents.collaboration.goal_delegator.delegate_team_goal", mock_delegate)

    res = await execution.execute_default_orchestrator(
        session_id="test_team_sess",
        message="Hãy giao cho team software_crew thiết kế hệ thống cache Redis",
        chat_history=[]
    )

    assert "team-receipt" in res.get("output", "")
    assert called_with.get("objective") == "Hãy giao cho team software_crew thiết kế hệ thống cache Redis"

