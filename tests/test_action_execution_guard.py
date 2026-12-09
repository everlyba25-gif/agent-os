import pytest
from src.agents.action_guard import verify_and_guard_agent_action, ActionGuardReport


def test_guard_passes_normal_text_chat():
    report = verify_and_guard_agent_action(
        output_text="Xin chào! Tôi có thể giúp gì cho bạn hôm nay?",
        user_input="Chào bạn",
        steps=[],
        session_id="s1"
    )
    assert report.is_valid is True
    assert report.retry_directive is None


def test_guard_intercepts_fake_completion_with_zero_steps():
    fake_output = "Tôi đã hoàn thành việc tạo file báo cáo và lưu thành công vào disk."
    report = verify_and_guard_agent_action(
        output_text=fake_output,
        user_input="Hãy viết báo cáo thị trường vào file report.md",
        steps=[],
        session_id="s1"
    )
    assert report.is_valid is False
    assert report.violation_type == "FAKE_COMPLETION"
    assert "write_file" in report.retry_directive


def test_guard_intercepts_unparsed_tool_json():
    raw_json = '{"name": "write_file", "parameters": {"file_path": "report.md", "content": "test"}}'
    report = verify_and_guard_agent_action(
        output_text=raw_json,
        user_input="Ghi file",
        steps=[],
        session_id="s1"
    )
    assert report.is_valid is False
    assert report.violation_type == "UNPARSED_JSON"


def test_guard_passes_when_tool_was_actually_executed():
    class DummyAction:
        tool = "write_file"
        tool_input = {"file_path": "report.md"}

    report = verify_and_guard_agent_action(
        output_text="Tôi đã ghi xong file `report.md` theo yêu cầu của bạn.",
        user_input="Ghi file report.md",
        steps=[(DummyAction(), "File written successfully")],
        session_id="s1"
    )
    assert report.is_valid is True


def test_guard_detects_claimed_files_missing_from_disk():
    # If the text claims a specific new chapter/report was created, but 0 steps ran
    report = verify_and_guard_agent_action(
        output_text="Bản nháp đã được lưu tại `chapter-999-never-existed.md` thành công.",
        user_input="Viết chương 999",
        steps=[],
        session_id="s1"
    )
    assert report.is_valid is False
    assert report.violation_type in ["FAKE_COMPLETION", "MISSING_CLAIMED_FILE"]
