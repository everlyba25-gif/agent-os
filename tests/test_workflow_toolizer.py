import pytest
from src.agents.workflows.toolizer import extract_workflow_parameters, generate_workflow_tool_schema, publish_workflow_as_tool
from src.api.tools import AGENT_TOOLS


def test_extract_workflow_parameters():
    tasks = [
        {
            "id": "n1",
            "type": "input",
            "prompt": "Vui lòng cung cấp {{file_path*}} và chọn định dạng {{output_format|audio}} với số ảnh {{num_images|3}}."
        },
        {
            "id": "n2",
            "type": "agent",
            "prompt": "Xử lý với giới hạn {{max_tokens|2000}} từ {{nodes.n1}} và {{item}} / {{item.text}} / {{variables.env}}"
        }
    ]

    params = extract_workflow_parameters(tasks)
    assert "file_path" in params
    assert params["file_path"]["required"] is True
    assert params["file_path"]["type"] == "string"

    assert "output_format" in params
    assert params["output_format"]["required"] is False
    assert params["output_format"]["default"] == "audio"

    assert "num_images" in params
    assert params["num_images"]["type"] == "number"

    assert "max_tokens" in params
    assert "nodes.n1" not in params
    assert "item" not in params
    assert "item.text" not in params
    assert "variables.env" not in params


def test_generate_workflow_tool_schema():
    tasks = [
        {
            "id": "n1",
            "type": "input",
            "prompt": "Cung cấp {{input_url*}} và {{language|vi}}"
        }
    ]
    schema = generate_workflow_tool_schema("tts-test-wf", "TTS Synthesizer", tasks)
    assert schema["name"] == "run_workflow_tts_test_wf"
    assert "TTS Synthesizer" in schema["description"]
    assert "input_url" in schema["parameters"]["properties"]
    assert "input_url" in schema["parameters"]["required"]
    assert "language" in schema["parameters"]["properties"]
    assert "language" not in schema["parameters"]["required"]


def test_publish_workflow_as_tool(monkeypatch):
    crew_id = "demo_wf_tool"
    tasks = [{"id": "n1", "type": "input", "prompt": "Tham số: {{user_query*}}"}]
    edges = []

    res = publish_workflow_as_tool(crew_id, "Demo Query Workflow", tasks, edges)
    tool_name = res["tool_name"]
    found_tool = next((t for t in AGENT_TOOLS if getattr(t, "name", None) == tool_name), None)
    assert found_tool is not None
    assert found_tool.name == tool_name
