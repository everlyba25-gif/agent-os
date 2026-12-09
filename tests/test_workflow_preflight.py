from unittest.mock import patch
from src.agents.workflows.preflight import run_workflow_preflight


def test_preflight_detects_missing_imap_env(monkeypatch):
    for k in ("IMAP_HOST", "IMAP_USER", "IMAP_PASS"):
        monkeypatch.delenv(k, raising=False)

    tasks = [{"id": "n2", "type": "agent", "prompt": "Use run_skill imap-smtp-email search"}]
    with patch("src.agents.workflows.preflight._read_skill_env", return_value={}):
        res = run_workflow_preflight(tasks, check_llm=False)

    assert res["ok"] is False
    assert any("imap-smtp-email" in e for e in res["errors"])


def test_preflight_passes_when_one_llm_is_healthy():
    tasks = [{"id": "n1", "type": "agent", "prompt": "Summarize topic"}]
    with patch("src.agents.workflows.preflight.check_llm_endpoints_health", return_value=(True, [])):
        res = run_workflow_preflight(tasks, check_llm=True)

    assert res["ok"] is True
    assert res["errors"] == []


def test_preflight_fails_when_all_llms_down():
    tasks = [{"id": "n1", "type": "agent", "prompt": "Summarize topic"}]
    with patch(
        "src.agents.workflows.preflight.check_llm_endpoints_health",
        return_value=(False, ["NVIDIA: HTTP 503", "Ollama: HTTP 402"]),
    ):
        res = run_workflow_preflight(tasks, check_llm=True)

    assert res["ok"] is False
    assert any("503" in e and "402" in e for e in res["errors"])
