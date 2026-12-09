import pytest
from src.agents.workflows.compiler import compile_prompt_to_dag, validate_dag_structure, coedit_workflow_dag


def test_compile_prompt_to_dag_basic():
    prompt = "Quy trình tổng hợp tin tức: cào web các trang báo, dịch sang tiếng Việt, và lưu thành file markdown."
    dag = compile_prompt_to_dag(prompt)

    assert "crew_id" in dag
    assert "name" in dag
    assert len(dag["tasks"]) >= 3
    assert len(dag["edges"]) >= 2

    # Check tasks have coordinates and valid IDs
    task_ids = {t["id"] for t in dag["tasks"]}
    for t in dag["tasks"]:
        assert "x" in t and "y" in t
        assert isinstance(t["x"], (int, float))
        assert isinstance(t["y"], (int, float))

    # Check edges connect existing nodes
    for e in dag["edges"]:
        from_id = e.get("from_node") or e.get("from")
        to_id = e.get("to_node") or e.get("to")
        assert from_id in task_ids
        assert to_id in task_ids

    # Structure validation
    assert validate_dag_structure(dag["tasks"], dag["edges"]) is True


def test_compile_prompt_to_dag_conditional():
    prompt = "Đọc file văn bản, nếu người dùng muốn tạo video thì sinh ảnh minh họa và ghép video, nếu không thì chỉ đọc ra audio mp3."
    dag = compile_prompt_to_dag(prompt)

    assert len(dag["tasks"]) >= 4
    has_router = any(t.get("type") == "router" for t in dag["tasks"])
    assert has_router is True

    # Validate DAG structure has no cycles
    assert validate_dag_structure(dag["tasks"], dag["edges"]) is True


def test_compile_prompt_to_dag_empty_or_fallback():
    prompt = "Phân tích báo cáo tài chính"
    dag = compile_prompt_to_dag(prompt)
    assert dag["crew_id"].startswith("workflow-") or len(dag["crew_id"]) > 0
    assert len(dag["tasks"]) >= 2
    assert validate_dag_structure(dag["tasks"], dag["edges"]) is True


def test_coedit_workflow_dag_add_translation():
    tasks = [
        {"id": "n1", "type": "input", "label": "Nhập dữ liệu"},
        {"id": "n2", "type": "tool", "label": "Chuyển đổi TTS"},
        {"id": "n3", "type": "output", "label": "Xuất file"},
    ]
    edges = [
        {"from": "n1", "to": "n2"},
        {"from": "n2", "to": "n3"},
    ]
    res = coedit_workflow_dag("Thêm bước dịch tiếng Nhật trước node TTS", tasks, edges)

    assert len(res["tasks"]) == 4
    assert any("dịch" in t["label"].lower() for t in res["tasks"])
    assert validate_dag_structure(res["tasks"], res["edges"]) is True
    assert "explanation" in res


def test_coedit_workflow_dag_remove_node():
    tasks = [
        {"id": "n1", "type": "input", "label": "Nhập dữ liệu"},
        {"id": "n2", "type": "agent", "label": "Kiểm tra trung gian"},
        {"id": "n3", "type": "output", "label": "Xuất file"},
    ]
    edges = [
        {"from": "n1", "to": "n2"},
        {"from": "n2", "to": "n3"},
    ]
    res = coedit_workflow_dag("Xóa node n2", tasks, edges)

    assert len(res["tasks"]) == 2
    assert not any(t["id"] == "n2" for t in res["tasks"])
    assert any(e["from"] == "n1" and e["to"] == "n3" for e in res["edges"])
    assert validate_dag_structure(res["tasks"], res["edges"]) is True
