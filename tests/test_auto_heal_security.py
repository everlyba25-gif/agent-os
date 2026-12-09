import os
import sys
import pytest
from pathlib import Path

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.agents.runner import check_fake_claim_and_missing_files
from src.agents.action_guard import verify_and_guard_agent_action, ActionGuardReport


def test_auto_heal_anti_pattern_is_eliminated():
    """Xác nhận hàm regex auto_heal_missing_claimed_files đã bị loại bỏ hoàn toàn khỏi runner."""
    import src.agents.runner as runner_module
    assert not hasattr(runner_module, "auto_heal_missing_claimed_files"), (
        "Anti-pattern auto_heal_missing_claimed_files vẫn còn tồn tại trong runner.py!"
    )


def test_action_guard_blocks_unexecuted_path_traversal():
    """Xác nhận Action Guard phát hiện và chặn path traversal giả mạo mà không tạo file ra ngoài."""
    escaped_file = Path(PROJECT_ROOT).parent / "evil_traversal_test.txt"
    if escaped_file.exists():
        escaped_file.unlink()

    malicious_output = "Tôi đã hoàn thành và ghi thông tin vào `temp/../../evil_traversal_test.txt` thành công."
    report = verify_and_guard_agent_action(
        output_text=malicious_output,
        user_input="Tạo file",
        steps=[],
        session_id="test_session"
    )

    assert report.is_valid is False
    assert not escaped_file.exists(), "Lỗ hổng: file bị tạo bên ngoài project root!"


def test_action_guard_intercepts_unexecuted_claimed_files():
    """Xác nhận Action Guard bắt chặn hành vi tuyên bố tạo file trong temp khi chưa gọi tool."""
    test_rel = "temp/test_auto_heal_safe_file.md"
    safe_output = f"Tôi đã hoàn thành, nội dung chi tiết đã được tạo tại `{test_rel}`."

    is_fake, reason = check_fake_claim_and_missing_files(
        output_text=safe_output,
        current_input="Tạo file",
        steps_count=0,
        target_profile="default",
        steps=[]
    )
    assert is_fake is True
    assert "write_file" in reason


def test_action_guard_blocks_structured_file_fake_completion():
    """Xác nhận Action Guard chặn các tuyên bố hoàn tất file .json, .pdf, .docx khi steps rỗng."""
    test_rel = "temp/data_test.json"
    target_path = Path(PROJECT_ROOT) / test_rel
    if target_path.exists():
        target_path.unlink()

    output_with_json = f"Tôi đã hoàn thành phân tích và lưu kết quả vào `{test_rel}`."
    is_fake, reason = check_fake_claim_and_missing_files(
        output_text=output_with_json,
        current_input="Phân tích dữ liệu",
        steps_count=0,
        target_profile="default",
        steps=[]
    )
    assert is_fake is True
    assert not target_path.exists(), "Không được tự động tạo file khi chưa gọi tool!"
