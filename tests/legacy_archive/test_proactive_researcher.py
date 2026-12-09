import pytest
from src.agents.profiles.proactive_researcher import execute_proactive_research

def test_proactive_research_execution(tmp_path):
    out_file = str(tmp_path / "proactive_notes.md")
    res = execute_proactive_research(
        topic="OpenAI Dots VM Isolation",
        output_path=out_file
    )
    assert res["success"] is True
    assert res["file_created"] == out_file
    with open(out_file, "r", encoding="utf-8") as f:
        content = f.read()
    assert "OpenAI Dots VM Isolation" in content
