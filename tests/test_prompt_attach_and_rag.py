import pytest
from src.api.tools import AGENT_TOOLS, query_agent_documents
from src.api.main import ChatRequest

def test_query_agent_documents_tool_registered():
    tool_names = [t.name for t in AGENT_TOOLS]
    assert "query_agent_documents" in tool_names

def test_chat_request_schema():
    req = ChatRequest(
        session_id="session_test_123",
        message="Test message with attachment",
        project_id=42,
        document_ids=[1, 2, 3]
    )
    assert req.session_id == "session_test_123"
    assert req.project_id == 42
    assert req.document_ids == [1, 2, 3]
