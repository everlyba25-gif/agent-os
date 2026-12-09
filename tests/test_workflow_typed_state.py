from __future__ import annotations
import pytest
from src.agents.workflows.state import WorkflowStateContainer


def test_resolve_json_path():
    state = WorkflowStateContainer()
    state.set_node_output("search_node", {
        "articles": [
            {"title": "Agent-OS V3 Architecture", "score": 9.5}
        ]
    })
    
    val = state.resolve_value("{{nodes.search_node.articles[0].title}}")
    assert val == "Agent-OS V3 Architecture"


def test_resolve_json_path_with_data_accessor():
    state = WorkflowStateContainer()
    state.set_node_output("search_node", {
        "articles": [
            {"title": "Agent-OS V3 Architecture", "score": 9.5}
        ]
    })
    
    # Testing syntax from brief: {{nodes.node_id.data.path.to.field}}
    val = state.resolve_value("{{nodes.search_node.data.articles[0].score}}")
    assert val == 9.5

    # Direct resolve_json_path call
    direct_val = state.resolve_json_path("nodes.search_node.data.articles[0].title")
    assert direct_val == "Agent-OS V3 Architecture"


def test_safe_nested_traversal_missing_keys_and_indices():
    state = WorkflowStateContainer()
    state.set_node_output("search_node", {
        "articles": [
            {"title": "Agent-OS V3 Architecture", "score": 9.5}
        ]
    })
    
    # Missing node
    assert state.resolve_value("{{nodes.nonexistent.data}}") is None
    # Missing key in dict
    assert state.resolve_value("{{nodes.search_node.nonexistent}}") is None
    # Out of range list index
    assert state.resolve_value("{{nodes.search_node.articles[99].title}}") is None
    # Negative valid index
    assert state.resolve_value("{{nodes.search_node.articles[-1].score}}") == 9.5
    # Negative out of range index
    assert state.resolve_value("{{nodes.search_node.articles[-5].score}}") is None
    # Invalid key access on list
    assert state.resolve_value("{{nodes.search_node.articles.some_field}}") is None


def test_string_interpolation_with_placeholders():
    state = WorkflowStateContainer()
    state.set_node_output("search_node", {
        "articles": [
            {"title": "Agent-OS V3 Architecture", "score": 9.5}
        ]
    })
    state.set_variable("user", "Alice")
    
    interpolated = state.resolve_value(
        "Hello {{variables.user}}, found {{nodes.search_node.articles[0].title}} (score: {{nodes.search_node.articles[0].score}})!"
    )
    assert interpolated == "Hello Alice, found Agent-OS V3 Architecture (score: 9.5)!"


def test_preserve_structured_json_without_truncation():
    state = WorkflowStateContainer()
    large_payload = {
        "items": [{"id": i, "content": f"Large content text block {i} " * 50} for i in range(20)]
    }
    state.set_node_output("generator_node", large_payload)
    
    # Exact placeholder must return typed dictionary/list directly without stringifying or truncating
    resolved = state.resolve_value("{{nodes.generator_node.items}}")
    assert isinstance(resolved, list)
    assert len(resolved) == 20
    assert resolved[0]["id"] == 0
    assert "Large content text block 0" in resolved[0]["content"]

    # In string interpolation, it should output valid JSON
    str_resolved = state.resolve_value("Payload: {{nodes.generator_node.items[0]}}")
    assert 'Payload: {' in str_resolved
    assert '"id": 0' in str_resolved
    assert "... [TRUNCATED" not in str_resolved


def test_set_node_output_json_string_parsing():
    state = WorkflowStateContainer()
    # Plain JSON string
    state.set_node_output("json_api", '{"status": "ok", "code": 200, "metrics": {"latency_ms": 12.5}}')
    assert state.resolve_value("{{nodes.json_api.metrics.latency_ms}}") == 12.5

    # Markdown code block with JSON
    markdown_json = "```json\n{\"decision\": \"APPROVE\", \"confidence\": 0.98}\n```"
    state.set_node_output("llm_structured", markdown_json)
    assert state.resolve_value("{{nodes.llm_structured.decision}}") == "APPROVE"
    assert state.resolve_value("{{nodes.llm_structured.confidence}}") == 0.98


def test_variables_and_vars_resolution():
    state = WorkflowStateContainer()
    state.set_variable("env", "production")
    state.set_variable("config", {"timeout": 30, "retries": 3})
    
    assert state.resolve_value("{{variables.env}}") == "production"
    assert state.resolve_value("{{vars.env}}") == "production"
    assert state.resolve_value("{{variables.config.timeout}}") == 30
    assert state.resolve_value("{{vars.config.retries}}") == 3


def test_recursive_dict_and_list_resolution():
    state = WorkflowStateContainer()
    state.set_node_output("step1", {"name": "Pipeline V3", "version": 3})
    
    task_config = {
        "title": "{{nodes.step1.name}}",
        "tags": ["v{{nodes.step1.version}}", "release"],
        "metadata": {
            "full_name": "Project {{nodes.step1.name}} v{{nodes.step1.version}}"
        }
    }
    
    resolved = state.resolve_value(task_config)
    assert resolved == {
        "title": "Pipeline V3",
        "tags": ["v3", "release"],
        "metadata": {
            "full_name": "Project Pipeline V3 v3"
        }
    }


def test_build_upstream_context_with_typed_state():
    from src.agents.workflows.context import build_upstream_context
    state = WorkflowStateContainer()
    state.set_node_output("parent1", {"status": "ok", "items": [1, 2, 3]})

    adj_in = {"child": [{"from": "parent1"}]}
    tasks_by_id = {"parent1": {"id": "parent1", "label": "Source Data"}}

    ctx = build_upstream_context("child", adj_in, {}, tasks_by_id, state_container=state)
    assert "--- Output from 'Source Data' ---" in ctx
    assert '"status": "ok"' in ctx
    assert '"items": [\n    1,\n    2,\n    3\n  ]' in ctx


def test_workflow_engine_typed_state_flow(monkeypatch):
    from src.agents.workflows.engine import _execute_dag_workflow
    import uuid

    # Mock broadcaster to prevent SSE errors during offline testing
    monkeypatch.setattr("src.api.workflow_sse.workflow_broadcaster.publish_sync", lambda *args, **kwargs: None)

    crew_id = f"test_flow_{uuid.uuid4().hex[:6]}"
    run_id = f"run_{uuid.uuid4().hex[:6]}"

    tasks = [
        {
            "id": "fetch_user",
            "type": "input",
            "label": "Fetch User",
            "prompt": '{"user": "Bob", "role": "admin", "permissions": ["read", "write"]}'
        },
        {
            "id": "format_greeting",
            "type": "input",
            "label": "Format Greeting",
            "prompt": "Hello {{nodes.fetch_user.user}}, your role is {{nodes.fetch_user.role}} with permission: {{nodes.fetch_user.permissions[0]}}"
        }
    ]
    edges = [
        {"from": "fetch_user", "to": "format_greeting"}
    ]

    state = _execute_dag_workflow(crew_id, tasks, edges, run_id=run_id)
    
    # Verify node outputs in state container
    greeting = state.get_node_output("format_greeting")
    assert greeting == "Hello Bob, your role is admin with permission: read"

