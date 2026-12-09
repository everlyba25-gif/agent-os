"""Tests for MemoryDB (sqlite persistence layer)."""
import pytest


def test_add_and_get_session_history(memory_db_path):
    db = memory_db_path
    db.add_message("sess1", "user", "Hello")
    db.add_message("sess1", "assistant", "Hi there")
    history = db.get_session_history("sess1")
    assert [(r[1], r[2]) for r in history] == [("user", "Hello"), ("assistant", "Hi there")]


def test_get_chat_sessions_returns_title(memory_db_path):
    db = memory_db_path
    db.add_message("sessA", "user", "My first question")
    sessions = db.get_chat_sessions()
    assert any(s["session_id"] == "sessA" and "My first question" in s["title"] for s in sessions)


def test_delete_assistant_removes_pair(memory_db_path):
    db = memory_db_path
    uid = db.add_message("s", "user", "U1")
    aid = db.add_message("s", "assistant", "A1")
    deleted = db.delete_message(aid)
    assert set(deleted) == {uid, aid}
    assert db.get_session_history("s") == []


def test_delete_user_removes_pair(memory_db_path):
    db = memory_db_path
    uid = db.add_message("s", "user", "U1")
    aid = db.add_message("s", "assistant", "A1")
    deleted = db.delete_message(uid)
    assert set(deleted) == {uid, aid}
    assert db.get_session_history("s") == []


def test_delete_session(memory_db_path):
    db = memory_db_path
    db.add_message("s", "user", "U1")
    db.add_message("s", "assistant", "A1")
    db.delete_session("s")
    assert db.get_session_history("s") == []


def test_kanban_crud(memory_db_path):
    db = memory_db_path
    tid = db.add_kanban_task("Task 1", "desc")
    assert isinstance(tid, int)
    assert len(db.get_tasks_by_status()) == 1
    assert len(db.get_tasks_by_status("todo")) == 1
    db.update_task_status(tid, "done")
    assert len(db.get_tasks_by_status("done")) == 1
    assert len(db.get_tasks_by_status("todo")) == 0


def test_cron_task_crud(memory_db_path):
    db = memory_db_path
    cid = db.add_cron_task("* * * * *", "Hourly")
    tasks = db.get_all_cron_tasks()
    assert any(t["id"] == cid for t in tasks)
    assert db.update_cron_task(cid, "*/5 * * * *", "Every5", "d", "/p.sh", "sk", "Local") is True
    tasks = db.get_all_cron_tasks()
    updated = next(t for t in tasks if t["id"] == cid)
    assert updated["cron_expression"] == "*/5 * * * *"
    assert updated["title"] == "Every5"
    db.update_cron_task_status(cid, "disabled")
    assert next(t for t in db.get_all_cron_tasks() if t["id"] == cid)["status"] == "disabled"
    db.delete_cron_task(cid)
    assert all(t["id"] != cid for t in db.get_all_cron_tasks())


def test_cron_runs(memory_db_path):
    db = memory_db_path
    cid = db.add_cron_task("* * * * *", "T")
    db.add_cron_run("run1", cid, "running")
    db.append_cron_run_log("run1", "log line")
    db.update_cron_run_status("run1", "success")
    runs = db.get_cron_runs()
    assert any(r["id"] == "run1" and r["status"] == "success" for r in runs)
    assert any("log line" in r["log_output"] for r in runs if r["id"] == "run1")
    filtered = db.get_cron_runs(cid)
    assert all(r["cron_task_id"] == cid for r in filtered)
    db.delete_cron_run("run1")
    assert all(r["id"] != "run1" for r in db.get_cron_runs())


def test_workflow_crud(memory_db_path):
    db = memory_db_path
    db.save_workflow("crew1", '{"t":1}', '{"e":2}', "Flow")
    wf = db.get_workflow("crew1")
    assert wf["crew_id"] == "crew1" and wf["name"] == "Flow"
    assert any(w["crew_id"] == "crew1" for w in db.get_all_workflows())
    db.update_workflow_node_status("crew1", "n1", "done", result="ok", node_type="tool", duration_ms=10)
    results = db.get_workflow_results("crew1")
    node = next(r for r in results if r["node_id"] == "n1")
    assert node["status"] == "done" and node["result"] == "ok" and node["node_type"] == "tool"
    db.delete_workflow("crew1")
    assert db.get_workflow("crew1") is None
    assert db.get_workflow_results("crew1") == []


def test_mcp_crud(memory_db_path):
    db = memory_db_path
    mid = db.add_mcp_server("srv", "node", "--foo", "ENV=1")
    servers = db.get_all_mcp_servers()
    assert any(s["id"] == mid for s in servers)
    db.update_mcp_server_status(mid, "inactive")
    assert next(s for s in db.get_all_mcp_servers() if s["id"] == mid)["status"] == "inactive"
    db.delete_mcp_server(mid)
    assert all(s["id"] != mid for s in db.get_all_mcp_servers())


def test_channels_crud(memory_db_path):
    db = memory_db_path
    cid = db.add_channel("telegram", "tok", "https://wh")
    channels = db.get_all_channels()
    assert any(c["id"] == cid for c in channels)
    db.update_channel_status(cid, "active")
    assert db.get_channel_config("telegram")["platform"] == "telegram"
    db.update_channel_status(cid, "inactive")
    assert db.get_channel_config("telegram") is None
    db.delete_channel(cid)
    assert all(c["id"] != cid for c in db.get_all_channels())


def test_metrics(memory_db_path):
    db = memory_db_path
    db.add_metric(100, 5, 1.5)
    metrics = db.get_metrics()
    assert metrics and metrics[0]["token_count"] == 100


def test_user_profile(memory_db_path):
    db = memory_db_path
    db.set_user_profile("u1", "name", "Bob")
    assert db.get_user_profile("u1") == {"name": "Bob"}


def test_agent_profiles(memory_db_path):
    db = memory_db_path
    profiles = db.get_profiles()
    assert any(p["name"] == "default" for p in profiles)
    assert db.get_active_profile()["name"] == "default"

    db.create_profile("work", "OpenAI", "gpt-4", soul_content="be nice")
    assert any(p["name"] == "work" for p in db.get_profiles())

    db.set_active_profile("work")
    assert db.get_active_profile()["name"] == "work"

    db.update_profile("work", "Anthropic", "claude", "updated soul", "on", "#ff0000", "key", "https://b")
    updated = next(p for p in db.get_profiles() if p["name"] == "work")
    assert updated["provider"] == "Anthropic" and updated["color"] == "#ff0000"

    db.delete_profile("default")
    assert any(p["name"] == "default" for p in db.get_profiles())

    db.delete_profile("work")
    assert not any(p["name"] == "work" for p in db.get_profiles())


def test_save_and_get_agent_runs(memory_db_path):
    db = memory_db_path
    db.save_agent_run("r1", "s1", "default", "do thing", "done", ["step1"], "success", 12.5, "gpt")
    db.save_agent_run("r2", "s2", "work", "other task", "ok", [], "success", 1.0, "claude")
    result = db.get_agent_runs()
    assert "runs" in result and "total" in result
    assert result["total"] == 2

    filtered = db.get_agent_runs(profile_filter="work")
    assert filtered["total"] == 1 and filtered["runs"][0]["profile_name"] == "work"

    searched = db.get_agent_runs(search="do thing")
    assert all("do thing" in (r["prompt_full"] or "").lower() or "do thing" in (r["profile_name"] or "").lower()
               for r in searched["runs"])
    assert len(searched["runs"]) >= 1


def test_get_all_sessions(memory_db_path):
    db = memory_db_path
    db.add_message("s1", "user", "hi")
    result = db.get_all_sessions()
    assert "sessions" in result and "total" in result
    assert result["total"] == 1
