import json
import sqlite3

from src.database.migrations.schema import init_all_tables
from src.database.migrations.seeds import seed_builtin_workflows
from src.services.workflow_artifacts import delete_workflow_json_file


def test_deleted_workflow_is_not_reseeded(memory_db_path, tmp_path, monkeypatch):
    db = memory_db_path

    # Seed from a real JSON file in a temporary workflows/ directory
    fake_root = tmp_path
    wf_dir = fake_root / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    sample_wf = wf_dir / "temp-sample-wf.json"
    sample_wf.write_text(
        json.dumps({"crew_id": "temp-sample-wf", "label": "Temp Sample", "tasks": [], "edges": []}),
        encoding="utf-8",
    )

    # Save and delete workflow via repository
    db.save_workflow("temp-sample-wf", "[]", "[]", "Temp Sample")
    assert db.get_workflow("temp-sample-wf") is not None
    assert db.delete_workflow("temp-sample-wf") is True
    assert db.get_workflow("temp-sample-wf") is None

    # Even if JSON still exists on disk, seed_builtin_workflows must NOT re-insert it
    import src.database.migrations.seeds as seeds_mod
    monkeypatch.setattr(seeds_mod, "__file__", str(fake_root / "src" / "database" / "migrations" / "seeds.py"))
    conn = db.get_connection()
    try:
        seed_builtin_workflows(conn)
    finally:
        conn.close()
    assert db.get_workflow("temp-sample-wf") is None

    # Re-saving explicitly removes tombstone
    db.save_workflow("temp-sample-wf", "[]", "[]", "Temp Sample Re-added")
    assert db.get_workflow("temp-sample-wf") is not None


def test_delete_workflow_json_file_removes_matching_file(tmp_path, monkeypatch):
    import src.services.workflow_artifacts as wa_mod

    wf_dir = tmp_path / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    target_by_id = wf_dir / "custom-file-name.json"
    target_by_id.write_text(json.dumps({"crew_id": "my-wf", "tasks": [], "edges": []}), encoding="utf-8")
    keep_file = wf_dir / "other-wf.json"
    keep_file.write_text(json.dumps({"crew_id": "other-wf", "tasks": [], "edges": []}), encoding="utf-8")

    monkeypatch.setattr(wa_mod, "_PROJECT_ROOT", tmp_path)
    removed = delete_workflow_json_file("my-wf")

    assert target_by_id in removed
    assert not target_by_id.exists()
    assert keep_file.exists()
