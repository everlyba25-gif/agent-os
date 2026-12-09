"""
Tests for Pillar 4: Quality Assurance, Observability & DevOps
Validates:
  1. OpenTelemetry distributed tracing and span context tracking
  2. Prometheus metrics generation and export
  3. API v1 versioning across routers (/api/v1/kanban, /api/v1/employees, /api/v1/auth)
  4. Rate limiting sliding window enforcement and response headers
  5. Multi-tenant context scoping and query generation
  6. CI/CD workflow and Docker configuration files
"""

import os
import yaml
import pytest
from fastapi.testclient import TestClient

from src.safety.telemetry import (
    TraceSpan,
    telemetry_manager,
    generate_trace_id,
    generate_span_id,
    current_trace_id,
    current_span_id
)
from src.safety.ratelimit import SlidingWindowRateLimiter
from src.safety.tenant import (
    get_current_tenant,
    set_current_tenant,
    current_tenant_id,
    scoped_tenant_filter
)


def test_trace_span_recording_and_context():
    """Verifies that TraceSpan generates and tracks trace_id, duration, and status."""
    with TraceSpan("agent_task_execution", tags={"task_id": 42, "agent": "emp_lead_dev"}) as span:
        trace_id = current_trace_id.get()
        span_id = current_span_id.get()
        assert len(trace_id) == 32
        assert len(span_id) == 16
        assert span.name == "agent_task_execution"
        assert span.tags.get("task_id") == 42

    traces = telemetry_manager.get_traces(trace_id=trace_id)
    assert len(traces) >= 1
    recorded = traces[0]
    assert recorded["name"] == "agent_task_execution"
    assert recorded["status"] == "OK"
    assert recorded["duration_ms"] is not None


def test_prometheus_metrics_endpoint(client: TestClient):
    """Verifies Prometheus metrics output and endpoint response."""
    telemetry_manager.increment_counter("http_requests_total", 5)
    telemetry_manager.increment_counter("tasks_executed_total", 2)

    res = client.get("/api/v1/telemetry/metrics/prometheus")
    assert res.status_code == 200
    assert "agent_os_http_requests_total" in res.text
    assert "agent_os_tasks_executed_total" in res.text

    # Also test the traces API endpoint
    traces_res = client.get("/api/v1/telemetry/traces?limit=10")
    assert traces_res.status_code == 200
    assert "traces" in traces_res.json()


def test_api_v1_versioned_routes(client: TestClient):
    """Verifies that core system routes are accessible under /api/v1."""
    # 1. Kanban tasks
    res_tasks = client.get("/api/v1/kanban/tasks")
    assert res_tasks.status_code == 200
    assert "tasks" in res_tasks.json()

    # 2. Employees
    res_emp = client.get("/api/v1/employees")
    assert res_emp.status_code == 200
    assert "employees" in res_emp.json()

    # 3. Collaboration Patterns
    res_patterns = client.get("/api/v1/patterns")
    assert res_patterns.status_code == 200
    assert "patterns" in res_patterns.json()

    # 4. Tracing headers on response
    assert "x-trace-id" in res_tasks.headers or "X-Trace-ID" in res_tasks.headers
    assert "x-request-id" in res_tasks.headers or "X-Request-ID" in res_tasks.headers


def test_rate_limiter_sliding_window():
    """Verifies sliding window rate limiter calculation and rejection."""
    limiter = SlidingWindowRateLimiter(default_limit=5, window_seconds=60)
    key = "client_test_key"

    # First 5 requests must be allowed
    for i in range(5):
        allowed, remaining, _ = limiter.is_allowed(key)
        assert allowed is True
        assert remaining == 5 - i - 1

    # 6th request must be rejected
    allowed, remaining, reset_secs = limiter.is_allowed(key)
    assert allowed is False
    assert remaining == 0
    assert reset_secs > 0


def test_multi_tenant_context_scoping():
    """Verifies contextual tenant isolation and query generator."""
    assert get_current_tenant() == "default"

    token = set_current_tenant("org_enterprise_99")
    try:
        assert get_current_tenant() == "org_enterprise_99"
        sql_clause, params = scoped_tenant_filter("kanban_tasks")
        assert "kanban_tasks.tenant_id = ?" in sql_clause
        assert params == ("org_enterprise_99",)
    finally:
        current_tenant_id.reset(token)

    assert get_current_tenant() == "default"


def test_ci_and_docker_configurations():
    """Verifies presence and syntax of CI workflow and Docker Compose."""
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    ci_path = os.path.join(root_dir, ".github", "workflows", "ci.yml")
    assert os.path.exists(ci_path), "CI workflow file missing"

    with open(ci_path, "r", encoding="utf-8") as f:
        ci_content = yaml.safe_load(f)
    assert "jobs" in ci_content
    assert "test-and-validate" in ci_content["jobs"]

    docker_path = os.path.join(root_dir, "Dockerfile")
    assert os.path.exists(docker_path), "Dockerfile missing"

    compose_path = os.path.join(root_dir, "docker-compose.yml")
    assert os.path.exists(compose_path), "docker-compose.yml missing"
