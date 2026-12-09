import json
import pytest
from src.agents.workflows.validator import validate_workflow_dag

def test_video_dubbing_dag_validation():
    with open("skills/video-audio-tools/workflows/video-dubbing-online.json", "r", encoding="utf-8") as f:
        wf = json.load(f)
    tasks = wf.get("tasks", [])
    edges = wf.get("edges", [])
    valid, err = validate_workflow_dag(tasks, edges)
    assert valid, f"DAG validation failed: {err}"
    
    # Verify router node exists
    router_nodes = [t for t in tasks if t.get("type") == "router"]
    assert len(router_nodes) >= 1, "Workflow must contain at least one router node"
    router_id = router_nodes[0]["id"]
    
    # Check edges out of router have YES and NO labels
    out_edges = [e for e in edges if e.get("from") == router_id or e.get("from_node") == router_id]
    labels = {e.get("label", "").upper() for e in out_edges}
    assert "YES" in labels, "Router must have a YES outgoing edge"
    assert "NO" in labels, "Router must have a NO outgoing edge"

    # Verify YES edge goes to split-subtitles (bypassing extract & transcribe)
    yes_edge = next(e for e in out_edges if e.get("label", "").upper() == "YES")
    yes_target = yes_edge.get("to") or yes_edge.get("to_node")
    assert yes_target == "split-subtitles", f"Expected YES edge to route to 'split-subtitles', got '{yes_target}'"

    # Verify TTS uses universal tts skill with piper
    tts_task = next(t for t in tasks if t.get("id") == "tts-generate")
    assert "tts synthesize" in tts_task.get("prompt", "")
    assert "piper" in tts_task.get("prompt", "")


def test_router_condition_with_subtitles():
    from src.agents.workflows.router import call_fast_router_llm
    from unittest.mock import MagicMock
    mock_llm = MagicMock()
    mock_resp = MagicMock()
    mock_resp.content = '{"decision": "YES", "reason": "Subtitles were retrieved successfully"}'
    mock_llm.invoke.return_value = mock_resp

    upstream_success = "Checking subtitles...\n[SUBTITLES_STATUS] RETRIEVED (93 segments)\n✅ Subtitles converted"
    res = call_fast_router_llm(
        llm=mock_llm,
        condition="Did the download-source task successfully find and prepare existing subtitles JSON (indicated by SUBTITLES_STATUS: RETRIEVED or available subtitles)?",
        upstream_ctx=upstream_success,
        task_label="check-subtitles"
    )
    assert res["decision"] == "YES"


def test_router_condition_without_subtitles():
    from src.agents.workflows.router import call_fast_router_llm
    from unittest.mock import MagicMock
    mock_llm = MagicMock()
    mock_resp = MagicMock()
    mock_resp.content = '{"decision": "NO", "reason": "No subtitles found"}'
    mock_llm.invoke.return_value = mock_resp

    upstream_no_sub = "Checking subtitles...\n[SUBTITLES_STATUS] NOT_FOUND\nDownloading audio fallback..."
    res = call_fast_router_llm(
        llm=mock_llm,
        condition="Did the download-source task successfully find and prepare existing subtitles JSON (indicated by SUBTITLES_STATUS: RETRIEVED or available subtitles)?",
        upstream_ctx=upstream_no_sub,
        task_label="check-subtitles"
    )
    assert res["decision"] == "NO"

