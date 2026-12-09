from src.skills.manager import skill_manager

def test_skill_summary_pruning_excludes_unmatched_bloat():
    # Khi query về viết sách, chỉ trả về matched skills (hoặc rỗng nếu không match), không liệt kê 80 skill khác
    summary = skill_manager.get_level_0_summary("Viết chương 20 tiểu thuyết lịch sử")
    assert "Other Available Skills" not in summary
    assert len(summary) < 1500  # Ngưỡng token budget nghiêm ngặt
