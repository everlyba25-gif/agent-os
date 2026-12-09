"""
OpenTelemetry-compatible Structured Distributed Tracing and Metrics Module.
Provides:
  - Contextual Trace & Span ID generation (W3C standard)
  - Span timing and status tracking
  - In-memory circular buffer of traces
  - Structured JSON log formatter
  - Prometheus metrics formatting
  - Telemetry API router
"""

import time
import uuid
import json
import logging
from typing import Optional, Dict, List, Any
from contextvars import ContextVar
from dataclasses import dataclass, field, asdict
from fastapi import APIRouter

logger = logging.getLogger(__name__)

# Context variables for tracing
current_trace_id: ContextVar[str] = ContextVar("current_trace_id", default="")
current_span_id: ContextVar[str] = ContextVar("current_span_id", default="")


def generate_trace_id() -> str:
    """Generates a 32-character hex trace ID conforming to W3C TraceContext."""
    return uuid.uuid4().hex


def generate_span_id() -> str:
    """Generates a 16-character hex span ID conforming to W3C TraceContext."""
    return uuid.uuid4().hex[:16]


@dataclass
class SpanRecord:
    name: str
    trace_id: str
    span_id: str
    parent_span_id: Optional[str] = None
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    duration_ms: Optional[float] = None
    status: str = "OK"  # "OK" | "ERROR"
    tags: Dict[str, Any] = field(default_factory=dict)
    events: List[Dict[str, Any]] = field(default_factory=list)

    def finish(self, status: str = "OK"):
        self.end_time = time.time()
        self.duration_ms = round((self.end_time - self.start_time) * 1000, 2)
        self.status = status

    def to_dict(self) -> dict:
        return asdict(self)


class TelemetryManager:
    """Manages active spans, completed trace buffer, and metrics counters."""

    def __init__(self, max_traces: int = 500):
        self.max_traces = max_traces
        self._traces: List[SpanRecord] = []
        self._counters: Dict[str, int] = {
            "http_requests_total": 0,
            "tasks_executed_total": 0,
            "llm_calls_total": 0,
            "gate_checks_total": 0,
            "rate_limit_hits_total": 0,
        }

    def record_span(self, span: SpanRecord):
        self._traces.append(span)
        if len(self._traces) > self.max_traces:
            self._traces.pop(0)

    def increment_counter(self, name: str, value: int = 1):
        if name in self._counters:
            self._counters[name] += value
        else:
            self._counters[name] = value

    def get_traces(self, limit: int = 50, trace_id: Optional[str] = None) -> List[dict]:
        results = self._traces
        if trace_id:
            results = [s for s in results if s.trace_id == trace_id]
        return [s.to_dict() for s in results[-limit:]]

    def get_prometheus_metrics(self) -> str:
        """Formats metrics into Prometheus text-based exposition format."""
        lines = [
            "# HELP agent_os_http_requests_total Total HTTP requests handled",
            "# TYPE agent_os_http_requests_total counter",
            f"agent_os_http_requests_total {self._counters.get('http_requests_total', 0)}",
            "",
            "# HELP agent_os_tasks_executed_total Total agent tasks executed",
            "# TYPE agent_os_tasks_executed_total counter",
            f"agent_os_tasks_executed_total {self._counters.get('tasks_executed_total', 0)}",
            "",
            "# HELP agent_os_llm_calls_total Total LLM API calls executed",
            "# TYPE agent_os_llm_calls_total counter",
            f"agent_os_llm_calls_total {self._counters.get('llm_calls_total', 0)}",
            "",
            "# HELP agent_os_gate_checks_total Total quality gatekeeper checks",
            "# TYPE agent_os_gate_checks_total counter",
            f"agent_os_gate_checks_total {self._counters.get('gate_checks_total', 0)}",
            "",
            "# HELP agent_os_rate_limit_hits_total Total rate limit rejections",
            "# TYPE agent_os_rate_limit_hits_total counter",
            f"agent_os_rate_limit_hits_total {self._counters.get('rate_limit_hits_total', 0)}",
        ]
        return "\n".join(lines) + "\n"


telemetry_manager = TelemetryManager()


class TraceSpan:
    """Context manager for tracing execution blocks and recording telemetry spans."""

    def __init__(self, name: str, tags: Optional[Dict[str, Any]] = None):
        self.name = name
        self.tags = tags or {}
        self.span: Optional[SpanRecord] = None
        self._token_trace = None
        self._token_span = None

    def __enter__(self):
        trace_id = current_trace_id.get() or generate_trace_id()
        parent_span_id = current_span_id.get() or None
        span_id = generate_span_id()

        self._token_trace = current_trace_id.set(trace_id)
        self._token_span = current_span_id.set(span_id)

        self.span = SpanRecord(
            name=self.name,
            trace_id=trace_id,
            span_id=span_id,
            parent_span_id=parent_span_id,
            tags=self.tags
        )
        return self.span

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.span:
            status = "ERROR" if exc_type else "OK"
            if exc_val:
                self.span.events.append({"exception": str(exc_val)})
            self.span.finish(status)
            telemetry_manager.record_span(self.span)

        if self._token_trace:
            current_trace_id.reset(self._token_trace)
        if self._token_span:
            current_span_id.reset(self._token_span)


class StructuredJsonFormatter(logging.Formatter):
    """Formats log records as structured JSON including trace context."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "trace_id": current_trace_id.get() or None,
            "span_id": current_span_id.get() or None,
        }
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_entry, ensure_ascii=False)


# Router for Telemetry and Prometheus metrics
telemetry_router = APIRouter(prefix="/telemetry", tags=["telemetry"])


@telemetry_router.get("/traces")
async def get_traces_api(limit: int = 50, trace_id: Optional[str] = None):
    """Returns the recorded spans and traces."""
    traces = telemetry_manager.get_traces(limit=limit, trace_id=trace_id)
    return {"traces": traces, "count": len(traces)}


@telemetry_router.get("/metrics/prometheus")
async def get_prometheus_metrics_api():
    """Exposes Prometheus text formatted metrics."""
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse(telemetry_manager.get_prometheus_metrics(), media_type="text/plain; version=0.0.4")
