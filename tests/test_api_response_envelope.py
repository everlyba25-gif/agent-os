import pytest
from src.api.common.response import ApiResponse, ApiError, ApiMeta
from src.api.common.exceptions import (
    AgentOSException,
    ResourceNotFoundError,
    ResourceConflictError,
    ValidationFailedError
)

def test_api_response_ok_structure():
    data = {"id": 1, "name": "Agent A"}
    meta = ApiMeta(page=1, limit=20, total=1)
    res = ApiResponse.ok(data=data, meta=meta)

    assert res.success is True
    assert res.data == data
    assert res.error is None
    assert res.meta is not None
    assert res.meta.total == 1

    payload = res.model_dump()
    assert payload["success"] is True
    assert payload["data"]["name"] == "Agent A"
    assert payload["meta"]["limit"] == 20

def test_api_response_fail_structure():
    res = ApiResponse.fail(code="NOT_FOUND", message="Agent not found", details={"agent_id": "123"})
    assert res.success is False
    assert res.data is None
    assert res.error is not None
    assert res.error.code == "NOT_FOUND"
    assert res.error.message == "Agent not found"
    assert res.error.details == {"agent_id": "123"}

def test_custom_exceptions():
    err_nf = ResourceNotFoundError("Agent", "agent-999")
    assert err_nf.status_code == 404
    assert err_nf.code == "RESOURCE_NOT_FOUND"
    assert "Agent" in err_nf.message
    assert err_nf.details["resource"] == "Agent"

    err_cf = ResourceConflictError("Agent", "Agent Alpha already exists")
    assert err_cf.status_code == 409
    assert err_cf.code == "RESOURCE_CONFLICT"

    err_val = ValidationFailedError("Invalid payload", details={"field": "name cannot be empty"})
    assert err_val.status_code == 422
    assert err_val.code == "VALIDATION_FAILED"
