"""
Prompt-to-DAG Compiler for Unified Workflow Studio.
Translates natural language prompts into valid, executable DAG task pipelines.
"""

from __future__ import annotations
import os
import re
import json
import uuid
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


def validate_dag_structure(tasks: List[Dict[str, Any]], edges: List[Dict[str, Any]]) -> bool:
    """Verifies that the graph is non-empty, all edges reference valid tasks, and there are no cycles."""
    if not tasks:
        return False
    task_ids = {t["id"] for t in tasks}

    adj: Dict[str, List[str]] = {t["id"]: [] for t in tasks}
    for e in edges:
        from_id = e.get("from_node") or e.get("from")
        to_id = e.get("to_node") or e.get("to")
        if from_id not in task_ids or to_id not in task_ids:
            return False
        adj[from_id].append(to_id)

    # Cycle detection via DFS (3-color tracking: 0=unvisited, 1=visiting, 2=visited)
    color: Dict[str, int] = {tid: 0 for tid in task_ids}

    def has_cycle(u: str) -> bool:
        color[u] = 1
        for v in adj.get(u, []):
            if color[v] == 1:
                return True
            if color[v] == 0:
                if has_cycle(v):
                    return True
        color[u] = 2
        return False

    for tid in task_ids:
        if color[tid] == 0:
            if has_cycle(tid):
                return False

    return True


def _compute_dag_layout(tasks: List[Dict[str, Any]], edges: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Calculates clean horizontal ranks and vertical positions for tasks."""
    adj: Dict[str, List[str]] = {t["id"]: [] for t in tasks}
    in_degree: Dict[str, int] = {t["id"]: 0 for t in tasks}

    for e in edges:
        from_id = e.get("from_node") or e.get("from")
        to_id = e.get("to_node") or e.get("to")
        if from_id in adj and to_id in in_degree:
            adj[from_id].append(to_id)
            in_degree[to_id] += 1

    # Topological BFS rank assignment
    ranks: Dict[str, int] = {t["id"]: 0 for t in tasks}
    queue = [tid for tid, deg in in_degree.items() if deg == 0]
    if not queue and tasks:
        queue = [tasks[0]["id"]]

    while queue:
        curr = queue.pop(0)
        curr_rank = ranks[curr]
        for neighbor in adj.get(curr, []):
            if ranks[neighbor] < curr_rank + 1:
                ranks[neighbor] = curr_rank + 1
            in_degree[neighbor] -= 1
            if in_degree[neighbor] <= 0:
                queue.append(neighbor)

    # Group tasks by rank to layout Y coordinates
    rank_groups: Dict[int, List[Dict[str, Any]]] = {}
    for t in tasks:
        r = ranks.get(t["id"], 0)
        rank_groups.setdefault(r, []).append(t)

    updated_tasks = []
    for r, group in sorted(rank_groups.items()):
        total_in_rank = len(group)
        for idx, t in enumerate(group):
            x = 80 + r * 280
            # Center Y around 220
            y = 220 + (idx - (total_in_rank - 1) / 2.0) * 140
            t_copy = dict(t)
            t_copy["x"] = round(x)
            t_copy["y"] = round(y)
            updated_tasks.append(t_copy)

    return updated_tasks


def _heuristic_compile(prompt: str) -> Dict[str, Any]:
    """Deterministic heuristic compiler that generates valid pipelines based on intent keywords."""
    prompt_lower = prompt.lower()
    crew_id = f"workflow-{uuid.uuid4().hex[:8]}"

    tasks: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []

    # Check if there is conditional branching
    has_condition = any(kw in prompt_lower for kw in ["nếu", "if", "hoặc", "tùy chọn", "lựa chọn"])
    is_video_audio = any(kw in prompt_lower for kw in ["video", "audio", "tts", "giọng nói", "âm thanh", "đọc"])

    if is_video_audio and has_condition:
        name = "TTS & Video Multi-format Producer"
        tasks = [
            {
                "id": "n1",
                "type": "input",
                "label": "Nhập tham số",
                "prompt": "Chọn tệp văn bản {{file_path*}} và định dạng mong muốn: {{output_format|audio}}",
                "x": 80,
                "y": 200,
            },
            {
                "id": "n2",
                "type": "tool",
                "label": "Đọc nội dung văn bản",
                "prompt": "tts extract_text --input {{file_path}}",
                "toolName": "read_file",
                "x": 360,
                "y": 200,
            },
            {
                "id": "n3",
                "type": "router",
                "label": "Kiểm tra định dạng Video",
                "prompt": "",
                "condition": "output_format == 'video'",
                "branchPorts": ["YES", "NO"],
                "x": 640,
                "y": 200,
            },
            {
                "id": "n4_video",
                "type": "agent",
                "label": "Tạo kịch bản hình ảnh Video",
                "prompt": "Phân đoạn nội dung từ {{file_path}} thành kịch bản visual prompts.",
                "x": 920,
                "y": 120,
            },
            {
                "id": "n4_audio",
                "type": "tool",
                "label": "Chuyển giọng nói TTS",
                "prompt": "tts synthesize --input {{file_path}} --voice vi-VN-Standard-A",
                "toolName": "tts_synthesize",
                "x": 920,
                "y": 300,
            },
            {
                "id": "n5",
                "type": "output",
                "label": "Xuất bản thành phẩm",
                "prompt": "Tổng hợp kết quả chuyển đổi đa phương tiện.",
                "x": 1200,
                "y": 200,
            },
        ]
        edges = [
            {"from": "n1", "to": "n2"},
            {"from": "n2", "to": "n3"},
            {"from": "n3", "to": "n4_video", "label": "YES"},
            {"from": "n3", "to": "n4_audio", "label": "NO"},
            {"from": "n4_video", "to": "n5"},
            {"from": "n4_audio", "to": "n5"},
        ]
    elif "tin tức" in prompt_lower or "cào" in prompt_lower or "web" in prompt_lower or "search" in prompt_lower:
        name = "Web Scraping & Intelligence Synthesizer"
        tasks = [
            {
                "id": "n1",
                "type": "input",
                "label": "Chủ đề tìm kiếm",
                "prompt": "Nhập từ khóa chủ đề: {{query*}} và số trang: {{max_pages|5}}",
                "x": 80,
                "y": 200,
            },
            {
                "id": "n2",
                "type": "tool",
                "label": "Thu thập dữ liệu Web",
                "prompt": "Tìm kiếm thông tin theo {{query}}",
                "toolName": "web_search",
                "x": 360,
                "y": 200,
            },
            {
                "id": "n3",
                "type": "agent",
                "label": "Phân tích và Dịch thuật",
                "prompt": "Tổng hợp các bài viết tìm được, lọc thông tin quan trọng và dịch sang tiếng Việt.",
                "x": 640,
                "y": 200,
            },
            {
                "id": "n4",
                "type": "output",
                "label": "Lưu báo cáo Markdown",
                "prompt": "Xuất báo cáo tổng kết ra thư mục workspace/reports/.",
                "x": 920,
                "y": 200,
            },
        ]
        edges = [
            {"from": "n1", "to": "n2"},
            {"from": "n2", "to": "n3"},
            {"from": "n3", "to": "n4"},
        ]
    elif any(k in prompt_lower for k in ["song song", "hàng loạt", "for_each", "nhiều file", "parallel batch"]):
        name = "Parallel Batch Processing Pipeline"
        tasks = [
            {
                "id": "n1",
                "type": "input",
                "label": "Tham số đầu vào",
                "prompt": f"Dữ liệu đầu vào cho xử lý song song: {prompt[:80]}",
                "x": 80,
                "y": 200,
            },
            {
                "id": "n2",
                "type": "for_each",
                "label": "Xử lý song song các phần tử",
                "prompt": f"Xử lý từng mục {{{{item}}}} theo yêu cầu: {prompt}",
                "items_source": "{{n1.output}}",
                "concurrency_limit": 5,
                "item_max_retries": 2,
                "x": 380,
                "y": 200,
            },
            {
                "id": "n3",
                "type": "output",
                "label": "Tổng hợp kết quả",
                "prompt": "Tổng hợp toàn bộ kết quả đã xử lý song song thành báo cáo hoàn chỉnh.",
                "x": 680,
                "y": 200,
            },
        ]
        edges = [
            {"from": "n1", "to": "n2"},
            {"from": "n2", "to": "n3"},
        ]
    else:
        name = "Automated Task Pipeline"
        tasks = [
            {
                "id": "n1",
                "type": "input",
                "label": "Tham số đầu vào",
                "prompt": f"Dữ liệu khởi chạy quy trình: {prompt[:80]}",
                "x": 80,
                "y": 200,
            },
            {
                "id": "n2",
                "type": "agent",
                "label": "Xử lý & Phân tích chuyên sâu",
                "prompt": f"Thực hiện phân tích theo yêu cầu: {prompt}",
                "x": 360,
                "y": 200,
            },
            {
                "id": "n3",
                "type": "output",
                "label": "Tổng kết kết quả",
                "prompt": "Đóng gói kết quả và ghi nhận artifacts.",
                "x": 640,
                "y": 200,
            },
        ]
        edges = [
            {"from": "n1", "to": "n2"},
            {"from": "n2", "to": "n3"},
        ]

    tasks = _compute_dag_layout(tasks, edges)
    return {
        "crew_id": crew_id,
        "name": name,
        "tasks": tasks,
        "edges": edges,
    }


def compile_prompt_to_dag(prompt: str, domain: Optional[str] = None) -> Dict[str, Any]:
    """Compiles a user prompt into a structured DAG workflow with auto-layout."""
    if not prompt or not prompt.strip():
        return _heuristic_compile("Quy trình tự động hóa")

    # In test mode or when offline, fast-path to heuristic
    if not os.environ.get("PYTEST_CURRENT_TEST"):
        try:
            from src.api.llm import get_llm
            llm = get_llm()
            if llm:
                sys_msg = (
                    "You are an expert DAG Workflow Architect. Convert the user's description into a complete, valid DAG workflow.\n"
                    "Return ONLY a valid JSON object matching:\n"
                    "{\n"
                    '  "crew_id": "workflow-slug-id",\n'
                    '  "name": "Short Descriptive Title",\n'
                    '  "tasks": [\n'
                    '    {"id": "n1", "type": "input|agent|tool|router|for_each|output", "label": "...", "prompt": "...", "toolName": "", "condition": ""}\n'
                    "  ],\n"
                    '  "edges": [\n'
                    '    {"from": "n1", "to": "n2", "label": "YES/NO/optional"}\n'
                    "  ]\n"
                    "}\n"
                    "For parallel batch loops over lists or workspace globs, use type \"for_each\" with optional items_source (e.g. \"{{n1.output}}\" or \"glob:chunks/*.md\"), items_mode, concurrency_limit, item_max_retries, workspace_outputs, and {{item}} in prompt.\n"
                    "Do NOT wrap in markdown block."
                )
                resp = llm.invoke([{"role": "system", "content": sys_msg}, {"role": "user", "content": prompt}])
                content = resp.content if hasattr(resp, "content") else str(resp)
                clean_json = re.sub(r"^```(?:json)?\s*", "", content.strip())
                clean_json = re.sub(r"\s*```$", "", clean_json.strip())
                parsed = json.loads(clean_json)

                if "tasks" in parsed and "edges" in parsed:
                    # Add auto layout
                    parsed["tasks"] = _compute_dag_layout(parsed["tasks"], parsed["edges"])
                    if validate_dag_structure(parsed["tasks"], parsed["edges"]):
                        return parsed
        except Exception as e:
            logger.warning(f"LLM DAG compilation failed, falling back to heuristic: {e}")

    return _heuristic_compile(prompt)


def coedit_workflow_dag(
    instruction: str,
    tasks: List[Dict[str, Any]],
    edges: List[Dict[str, Any]],
    crew_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Co-edits an existing DAG workflow based on user natural language instruction.
    Applies updates (add/modify/remove nodes and edges), re-calculates auto-layout,
    and returns {"tasks": tasks, "edges": edges, "explanation": explanation}.
    """
    if not instruction or not instruction.strip():
        return {
            "tasks": tasks,
            "edges": edges,
            "explanation": "Không có chỉ thị chỉnh sửa nào được đưa ra.",
        }

    # 1. Try LLM if available and not testing
    if not os.environ.get("PYTEST_CURRENT_TEST"):
        try:
            from src.api.llm import get_llm
            llm = get_llm()
            if llm:
                sys_msg = (
                    "You are an expert DAG Workflow Co-Editor. The user wants to modify an existing DAG workflow.\n"
                    "Given the current tasks and edges, apply the user's instruction precisely.\n"
                    "You may:\n"
                    "- Add new tasks (type: input|agent|tool|router|for_each|output), specifying id, label, prompt, toolName, condition (and items_source, concurrency_limit, item_max_retries, workspace_outputs for for_each).\n"
                    "- Modify existing tasks (update label, prompt, toolName, condition, or type).\n"
                    "- Remove tasks that the user asked to delete.\n"
                    "- Update or add edges (from -> to, optional label 'YES'/'NO') to keep the graph a valid connected DAG.\n"
                    "Return ONLY a valid JSON object matching:\n"
                    "{\n"
                    '  "tasks": [\n'
                    '    {"id": "...", "type": "...", "label": "...", "prompt": "...", "toolName": "", "condition": ""}\n'
                    '  ],\n'
                    '  "edges": [\n'
                    '    {"from": "...", "to": "...", "label": "..."}\n'
                    '  ],\n'
                    '  "explanation": "Short summary in Vietnamese of what was changed/added/removed"\n'
                    "}\n"
                    "Do NOT wrap in markdown block."
                )
                user_msg = json.dumps({
                    "instruction": instruction,
                    "current_tasks": tasks,
                    "current_edges": edges,
                }, ensure_ascii=False)

                resp = llm.invoke([{"role": "system", "content": sys_msg}, {"role": "user", "content": user_msg}])
                content = resp.content if hasattr(resp, "content") else str(resp)
                clean_json = re.sub(r"^```(?:json)?\s*", "", content.strip())
                clean_json = re.sub(r"\s*```$", "", clean_json.strip())
                parsed = json.loads(clean_json)

                if "tasks" in parsed and "edges" in parsed:
                    # Normalize edges
                    normalized_edges = []
                    for e in parsed["edges"]:
                        from_id = e.get("from") or e.get("from_node")
                        to_id = e.get("to") or e.get("to_node")
                        if from_id and to_id:
                            normalized_edges.append({
                                "from": from_id,
                                "to": to_id,
                                "label": e.get("label"),
                            })
                    new_tasks = _compute_dag_layout(parsed["tasks"], normalized_edges)
                    if validate_dag_structure(new_tasks, normalized_edges):
                        return {
                            "tasks": new_tasks,
                            "edges": normalized_edges,
                            "explanation": parsed.get("explanation", "Đã cập nhật quy trình theo yêu cầu của bạn."),
                        }
        except Exception as e:
            logger.warning(f"LLM DAG co-editing failed, falling back to heuristic: {e}")

    # 2. Heuristic Co-Editing Fallback
    inst_lower = instruction.lower()
    mod_tasks = [dict(t) for t in tasks]
    mod_edges = [dict(e) for e in edges]
    explanation = "Đã cập nhật quy trình theo chỉ thị."

    # Heuristic 1: Remove node
    if any(kw in inst_lower for kw in ["xóa node", "xoá node", "remove node", "delete node"]):
        target_node = None
        for t in mod_tasks:
            t_id = t.get("id", "").lower()
            t_label = t.get("label", "").lower()
            if t_id in inst_lower or (len(t_label) > 3 and t_label in inst_lower):
                target_node = t
                break
        if target_node:
            t_id = target_node["id"]
            in_sources = [e.get("from") or e.get("from_node") for e in mod_edges if (e.get("to") or e.get("to_node")) == t_id]
            out_targets = [e.get("to") or e.get("to_node") for e in mod_edges if (e.get("from") or e.get("from_node")) == t_id]

            mod_tasks = [t for t in mod_tasks if t["id"] != t_id]
            mod_edges = [e for e in mod_edges if (e.get("from") or e.get("from_node")) != t_id and (e.get("to") or e.get("to_node")) != t_id]

            for src in in_sources:
                for tgt in out_targets:
                    if src and tgt and src != tgt and not any((e.get("from") or e.get("from_node")) == src and (e.get("to") or e.get("to_node")) == tgt for e in mod_edges):
                        mod_edges.append({"from": src, "to": tgt})
            explanation = f"Đã xóa node '{target_node.get('label', t_id)}' và nối lại các liên kết."

    # Heuristic 2: Add translation node
    elif any(kw in inst_lower for kw in ["dịch", "translate", "nhật", "tiếng nhật", "tiếng anh"]):
        new_id = f"node_translate_{len(mod_tasks) + 1}"
        new_task = {
            "id": new_id,
            "type": "agent",
            "label": "Dịch nội dung",
            "prompt": f"Dịch nội dung từ node trước: {instruction}",
            "toolName": "",
            "condition": "",
        }
        insert_idx = len(mod_tasks) - 1 if len(mod_tasks) > 1 else len(mod_tasks)
        for i, t in enumerate(mod_tasks):
            if any(k in t.get("label", "").lower() or k in t.get("id", "").lower() for k in ["tts", "output", "kết quả", "video"]):
                insert_idx = i
                break

        prev_node = mod_tasks[insert_idx - 1] if insert_idx > 0 else None
        target_node = mod_tasks[insert_idx] if insert_idx < len(mod_tasks) else None

        mod_tasks.insert(insert_idx, new_task)

        if prev_node and target_node:
            mod_edges = [e for e in mod_edges if not ((e.get("from") or e.get("from_node")) == prev_node["id"] and (e.get("to") or e.get("to_node")) == target_node["id"])]
            mod_edges.append({"from": prev_node["id"], "to": new_id})
            mod_edges.append({"from": new_id, "to": target_node["id"]})
        elif prev_node:
            mod_edges.append({"from": prev_node["id"], "to": new_id})

        explanation = f"Đã thêm bước 'Dịch nội dung' ({new_id}) vào trước '{target_node.get('label') if target_node else 'bước cuối'}'."

    # Heuristic 3: Add notification/slack
    elif any(kw in inst_lower for kw in ["slack", "thông báo", "email", "notify"]):
        new_id = f"node_notify_{len(mod_tasks) + 1}"
        new_task = {
            "id": new_id,
            "type": "tool",
            "label": "Gửi thông báo",
            "prompt": f"Gửi thông báo kết quả: {instruction}",
            "toolName": "notify_message",
            "condition": "",
        }
        last_node = mod_tasks[-1] if mod_tasks else None
        mod_tasks.append(new_task)
        if last_node:
            mod_edges.append({"from": last_node["id"], "to": new_id})
        explanation = f"Đã thêm node công cụ 'Gửi thông báo' ({new_id}) vào cuối quy trình."

    # Heuristic 4: Add router / condition
    elif any(kw in inst_lower for kw in ["router", "kiểm tra", "điều kiện", "rẽ nhánh", "nếu"]):
        new_id = f"node_router_{len(mod_tasks) + 1}"
        new_task = {
            "id": new_id,
            "type": "router",
            "label": "Kiểm tra điều kiện",
            "prompt": instruction,
            "toolName": "",
            "condition": "format == 'audio' or status == 'success'",
        }
        insert_idx = max(1, len(mod_tasks) - 1)
        prev_node = mod_tasks[insert_idx - 1]
        mod_tasks.insert(insert_idx, new_task)
        mod_edges.append({"from": prev_node["id"], "to": new_id})
        if insert_idx + 1 < len(mod_tasks):
            next_node = mod_tasks[insert_idx + 1]
            mod_edges.append({"from": new_id, "to": next_node["id"], "label": "YES"})
        explanation = f"Đã thêm node rẽ nhánh 'Kiểm tra điều kiện' ({new_id}) vào quy trình."

    # Heuristic 5: Default generic addition
    else:
        new_id = f"node_step_{len(mod_tasks) + 1}"
        new_task = {
            "id": new_id,
            "type": "agent",
            "label": instruction[:30].strip(),
            "prompt": instruction,
            "toolName": "",
            "condition": "",
        }
        last_node = mod_tasks[-1] if mod_tasks else None
        mod_tasks.append(new_task)
        if last_node:
            mod_edges.append({"from": last_node["id"], "to": new_id})
        explanation = f"Đã thêm bước mới '{new_task['label']}' ({new_id}) vào quy trình."

    normalized_edges = []
    for e in mod_edges:
        from_id = e.get("from") or e.get("from_node")
        to_id = e.get("to") or e.get("to_node")
        if from_id and to_id:
            normalized_edges.append({
                "from": from_id,
                "to": to_id,
                "label": e.get("label"),
            })

    final_tasks = _compute_dag_layout(mod_tasks, normalized_edges)
    validate_dag_structure(final_tasks, normalized_edges)

    return {
        "tasks": final_tasks,
        "edges": normalized_edges,
        "explanation": explanation,
    }
