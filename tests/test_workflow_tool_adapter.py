import pytest
from src.agents.workflows.tool_adapter import generate_workflow_tools, get_all_workflows


@pytest.mark.asyncio
async def test_generate_workflow_tools(monkeypatch):
    mock_registry = [
        {
            "crew_id": "code_audit_v2",
            "name": "Kiểm tra mã nguồn",
            "description": "Chạy audit bảo mật và lint mã nguồn",
            "input_schema": {
                "target_dir": {"type": "string", "description": "Thư mục cần kiểm tra"}
            }
        }
    ]
    from src.agents.workflows import tool_adapter
    monkeypatch.setattr(tool_adapter, "get_all_workflows", lambda: mock_registry)

    tools = generate_workflow_tools()
    assert len(tools) == 1
    tool = tools[0]
    assert tool.name == "wf_code_audit_v2"
    assert "target_dir" in tool.args_schema.model_fields


@pytest.mark.asyncio
async def test_invoke_workflow_tool_async(monkeypatch):
    mock_registry = [
        {
            "crew_id": "code_audit_v2",
            "name": "Kiểm tra mã nguồn",
            "description": "Chạy audit bảo mật và lint mã nguồn",
            "input_schema": {
                "target_dir": {"type": "string", "description": "Thư mục cần kiểm tra"}
            }
        }
    ]
    from src.agents.workflows import tool_adapter
    monkeypatch.setattr(tool_adapter, "get_all_workflows", lambda: mock_registry)

    tools = generate_workflow_tools()
    tool = tools[0]
    
    result = await tool.ainvoke({"target_dir": "/tmp/project"})
    assert result["action"] == "WORKFLOW_TRIGGERED"
    assert result["crew_id"] == "code_audit_v2"
    assert result["parameters"] == {"target_dir": "/tmp/project"}
    assert result["status"] == "RUNNING"
    assert "code_audit_v2" in result["message"]


def test_invoke_workflow_tool_sync(monkeypatch):
    mock_registry = [
        {
            "crew_id": "deploy_staging",
            "name": "Deploy Staging",
            "description": "Deploy to staging environment",
            "input_schema": {
                "env": {"type": "string", "description": "Environment name"}
            }
        }
    ]
    from src.agents.workflows import tool_adapter
    monkeypatch.setattr(tool_adapter, "get_all_workflows", lambda: mock_registry)

    tools = generate_workflow_tools()
    tool = tools[0]
    assert tool.name == "wf_deploy_staging"
    
    result = tool.invoke({"env": "staging-01"})
    assert result["action"] == "WORKFLOW_TRIGGERED"
    assert result["crew_id"] == "deploy_staging"
    assert result["parameters"] == {"env": "staging-01"}
    assert result["status"] == "RUNNING"


@pytest.mark.asyncio
async def test_multiple_workflows_closure_isolation(monkeypatch):
    mock_registry = [
        {
            "crew_id": "workflow_alpha",
            "name": "Alpha",
            "input_schema": {"param_a": {"description": "A"}}
        },
        {
            "crew_id": "workflow_beta",
            "name": "Beta",
            "input_schema": {"param_b": {"description": "B"}}
        }
    ]
    from src.agents.workflows import tool_adapter
    monkeypatch.setattr(tool_adapter, "get_all_workflows", lambda: mock_registry)

    tools = generate_workflow_tools()
    assert len(tools) == 2

    tool_alpha = next(t for t in tools if t.name == "wf_workflow_alpha")
    tool_beta = next(t for t in tools if t.name == "wf_workflow_beta")

    res_alpha = await tool_alpha.ainvoke({"param_a": "val_a"})
    res_beta = await tool_beta.ainvoke({"param_b": "val_b"})

    assert res_alpha["crew_id"] == "workflow_alpha"
    assert res_alpha["parameters"] == {"param_a": "val_a"}

    assert res_beta["crew_id"] == "workflow_beta"
    assert res_beta["parameters"] == {"param_b": "val_b"}


def test_get_all_workflows_real_db():
    workflows = get_all_workflows()
    assert isinstance(workflows, list)
