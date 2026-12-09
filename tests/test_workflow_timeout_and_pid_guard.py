import sys
import threading
import time
from pathlib import Path

from src.agents.workflows.dag_scheduler import _wait_with_activity_extension

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "translate-book" / "scripts"))
import batch_translator  # noqa: E402


def test_wait_with_activity_extension_aborts_when_idle(tmp_path):
    done = threading.Event()
    ok = _wait_with_activity_extension(
        done_event=done,
        target_temp_dir=str(tmp_path),
        base_timeout=1,
        max_total_timeout=5,
        inactivity_grace=2,
        crew_id="test-idle",
    )
    assert ok is False


def test_wait_with_activity_extension_extends_on_active_writes(tmp_path):
    done = threading.Event()

    def _writer():
        time.sleep(0.3)
        (tmp_path / "translate_progress.json").write_text('{"completed_chunks": 1}', encoding="utf-8")
        time.sleep(1.1)
        done.set()

    t = threading.Thread(target=_writer, daemon=True)
    t.start()

    ok = _wait_with_activity_extension(
        done_event=done,
        target_temp_dir=str(tmp_path),
        base_timeout=1,
        max_total_timeout=5,
        inactivity_grace=3,
        crew_id="test-active",
    )
    t.join(timeout=2)
    assert ok is True


def test_pid_lock_acquire_and_release(tmp_path):
    pid_file = batch_translator._acquire_pid_lock(tmp_path)
    assert pid_file.is_file()
    assert pid_file.read_text(encoding="utf-8").strip() == str(batch_translator.os.getpid())
    batch_translator._release_pid_lock(pid_file)
    assert not pid_file.exists()


def test_total_chunks_progress_and_deferred_straggler_retry(tmp_path, monkeypatch):
    import json

    run_dir = tmp_path / "run_01"
    book_dir = run_dir / "Book_temp"
    book_dir.mkdir(parents=True, exist_ok=True)
    for cid in ("chunk0001", "chunk0002", "chunk0003"):
        (book_dir / f"{cid}.md").write_text(f"# {cid}\nHello", encoding="utf-8")
    # Pre-existing chunk0001 should NOT subtract from total_chunks
    (book_dir / "output_chunk0001.md").write_text("# chunk0001\nXin chào", encoding="utf-8")
    (book_dir / "manifest.json").write_text(
        json.dumps(
            {
                "chunks": [
                    {"id": "chunk0001", "filename": "chunk0001.md"},
                    {"id": "chunk0002", "filename": "chunk0002.md"},
                    {"id": "chunk0003", "filename": "chunk0003.md"},
                ]
            }
        ),
        encoding="utf-8",
    )
    (book_dir / "request.json").write_text('{"target_lang": "vi"}', encoding="utf-8")
    monkeypatch.setattr(batch_translator, "load_llm_configs", lambda: [{"provider": "mock", "model": "m", "base_url": "http://localhost", "api_key": ""}])

    def fake_run_py(script_name, args, stdin_text=None, check=True):
        class Res:
            returncode = 0
            stdout = "{}"
            stderr = ""

        r = Res()
        if script_name == "run_state.py" and args[0] == "plan":
            r.stdout = json.dumps(
                {
                    "record_only_chunk_ids": ["chunk0001"],
                    "translation_chunk_ids": ["chunk0002", "chunk0003"],
                }
            )
        elif script_name == "merge_meta.py" and args[0] == "prepare-merge":
            r.stdout = json.dumps({"consumed_chunk_ids": []})
        return r

    monkeypatch.setattr(batch_translator, "_run_py", fake_run_py)

    calls = {"chunk0002": 0, "chunk0003": 0}

    def fake_call_llm(messages, configs, request_timeout=75.0, max_continuations=2, cancel_event=None, total_deadline=None):
        prompt = messages[0]["content"]
        cid = "chunk0002" if "chunk0002" in prompt else "chunk0003"
        calls[cid] += 1
        if cid == "chunk0002" and calls[cid] == 1:
            raise RuntimeError("simulated slow failure on pass 1")
        return f"<TRANSLATION>\nDịch {cid}\n</TRANSLATION><META_JSON>{{\"schema_version\":1,\"new_entities\":[],\"alias_hypotheses\":[],\"attribute_hypotheses\":[],\"used_term_sources\":[],\"conflicts\":[]}}</META_JSON>"

    monkeypatch.setattr(batch_translator, "call_llm_with_fallbacks", fake_call_llm)

    res = batch_translator._translate_all_batches_impl(
        temp_dir=book_dir,
        target_lang="vi",
        batch_size=2,
        concurrency=2,
        max_execution_time=30,
        max_attempts=2,
    )
    assert res["status"] == "ok"
    assert res["translated_count"] == 2
    assert not (book_dir / "failed_chunks.json").exists()

    prog = json.loads((run_dir / "translate_progress.json").read_text(encoding="utf-8"))
    assert prog["total_chunks"] == 3
    assert prog["completed_chunks"] == 3
    assert prog["failed_count"] == 0
