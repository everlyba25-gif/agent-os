"""Tests for kanban, image, and workflow tools."""

from unittest.mock import MagicMock

import pytest

from src.api.tools import kanban_tools, image_tools, workflow_tools


def test_create_kanban_task(monkeypatch):
    monkeypatch.setattr(
        "src.api.tools.kanban_tools.memory_db.add_kanban_task",
        lambda title, description="": 1,
    )
    monkeypatch.setattr("src.agents.orchestrator.trigger_orchestrator", lambda f: None)
    monkeypatch.setattr("src.api.llm.get_llm", lambda: "x")

    out = kanban_tools.create_kanban_task.invoke({"title": "Do thing"})
    assert "Successfully created Kanban task #" in out


def test_sandbox_execute(monkeypatch):
    monkeypatch.setattr("src.api.tools.kanban_tools.create_checkpoint", lambda m: "ok")
    monkeypatch.setattr(
        "src.api.tools.kanban_tools.sandbox_execute_python", lambda code, force_run=False: "ran"
    )

    assert kanban_tools.sandbox_execute.invoke({"code": "print(1)"}) == "ran"


def test_create_cron_task(monkeypatch):
    monkeypatch.setattr("src.api.tools.kanban_tools.memory_db.add_cron_task", lambda c, t, d="": 1)
    sched = MagicMock()
    sched.add_job = MagicMock()
    monkeypatch.setattr("src.agents.scheduler.get_scheduler", lambda: sched)

    out = kanban_tools.create_cron_task.invoke(
        {"cron_expression": "0 9 * * *", "title": "daily"}
    )
    assert "Successfully created Cron task" in out


def test_image_generate(monkeypatch, tmp_path):
    out_file = tmp_path / "img.png"
    monkeypatch.setattr(
        "src.api.tools.image_tools.resolve_safe_write_path", lambda p: str(out_file)
    )
    monkeypatch.setattr("src.api.tools.image_tools.os.makedirs", lambda *a, **k: None)

    resp = MagicMock()
    resp.read.return_value = b"bytes"
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: resp)

    out = image_tools.image_generate.invoke(
        {"prompt": "a cat", "aspect_ratio": "square", "output_path": "img.png"}
    )
    assert "Successfully generated" in out
    assert out_file.read_bytes() == b"bytes"


def test_image_generate_cloudflare_fallback(monkeypatch, tmp_path):
    import base64

    out_file = tmp_path / "cf_img.png"
    monkeypatch.setattr(
        "src.api.tools.image_tools.resolve_safe_write_path", lambda p: str(out_file)
    )
    monkeypatch.setattr("src.api.tools.image_tools.os.makedirs", lambda *a, **k: None)
    monkeypatch.setenv("IMG_ACCOUNT_ID", "acc-123")
    monkeypatch.setenv("IMG_API_TOKEN", "tok-456")

    def fail_primary(*a, **k):
        raise RuntimeError("Pollinations down")

    monkeypatch.setattr("urllib.request.urlopen", fail_primary)

    cf_resp = MagicMock()
    cf_resp.raise_for_status = MagicMock()
    cf_resp.json.return_value = {
        "success": True,
        "result": {"image": base64.b64encode(b"cf-png-bytes").decode("ascii")},
    }
    captured = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        return cf_resp

    monkeypatch.setattr("src.api.tools.image_tools.requests.post", fake_post)

    out = image_tools.image_generate.invoke(
        {"prompt": "a coffee shop", "aspect_ratio": "landscape", "output_path": "cf_img.png"}
    )
    assert "Successfully generated" in out
    assert out_file.read_bytes() == b"cf-png-bytes"
    assert "acc-123/ai/run/@cf/black-forest-labs/flux-1-schnell" in captured["url"]
    assert captured["headers"] == {"Authorization": "Bearer tok-456"}
    assert captured["json"]["steps"] == 4


def test_image_generate_fallback_missing_creds(monkeypatch, tmp_path):
    out_file = tmp_path / "fail.png"
    monkeypatch.setattr(
        "src.api.tools.image_tools.resolve_safe_write_path", lambda p: str(out_file)
    )
    monkeypatch.setattr("src.api.tools.image_tools.os.makedirs", lambda *a, **k: None)
    monkeypatch.delenv("IMG_ACCOUNT_ID", raising=False)
    monkeypatch.delenv("IMG_API_TOKEN", raising=False)
    monkeypatch.setattr(
        "urllib.request.urlopen", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Primary error"))
    )

    out = image_tools.image_generate.invoke(
        {"prompt": "a cat", "aspect_ratio": "square", "output_path": "fail.png"}
    )
    assert "Failed to generate image" in out
    assert "IMG_ACCOUNT_ID" in out


def test_run_workflow(monkeypatch):
    monkeypatch.setattr(
        "src.api.tools.workflow_tools.memory_db.get_all_workflows",
        lambda: [{"crew_id": "c1", "name": "w"}],
    )
    monkeypatch.setattr(
        "src.api.tools.workflow_tools.memory_db.get_workflow",
        lambda cid: {
            "tasks": '[{"id":"n1","type":"input","label":"x","prompt":"hello {{topic}}"}]',
            "edges": "[]",
        },
    )
    conn = MagicMock()
    conn.cursor.return_value = MagicMock()
    monkeypatch.setattr("src.api.tools.workflow_tools.memory_db.get_connection", lambda: conn)
    monkeypatch.setattr("src.agents.orchestrator.dispatch_workflow_layer", lambda *a, **k: None)

    out = workflow_tools.run_workflow.invoke(
        {"workflow_name_or_id": "w", "variables_json": '{"topic":"AI"}'}
    )
    assert isinstance(out, str)
    assert "Successfully dispatched" in out
