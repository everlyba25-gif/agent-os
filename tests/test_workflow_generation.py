"""
Tests for AI Workflow Generator API endpoint.
"""

import pytest
from fastapi.testclient import TestClient
import src.api.main as main
from src.api.main import app


class MockLLMResponse:
    def __init__(self, content):
        self.content = content


class MockLLM:
    def invoke(self, prompt):
        return MockLLMResponse(
            '{"crew_id": "test-ai-gen", "label": "🤖 Test Workflow", "tasks": [{"id": "n1", "type": "input", "label": "Start", "prompt": "test prompt", "x": 100, "y": 300}], "edges": []}'
        )


@pytest.fixture
def client_with_mock_llm(memory_db_path, monkeypatch):
    monkeypatch.setattr(main, "memory_db", memory_db_path)
    monkeypatch.setattr("src.api.workflow_router.get_llm", lambda index: MockLLM())
    return TestClient(app)


def test_generate_workflow_success(client_with_mock_llm):
    response = client_with_mock_llm.post(
        "/api/workflows/generate",
        json={"description": "Tạo quy trình làm việc tự động test"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["crewId"] == "test-ai-gen"
    assert data["name"] == "🤖 Test Workflow"
    assert len(data["tasks"]) == 1


def test_generate_workflow_empty_description(client_with_mock_llm):
    response = client_with_mock_llm.post(
        "/api/workflows/generate",
        json={"description": "   "}
    )
    assert response.status_code == 400
