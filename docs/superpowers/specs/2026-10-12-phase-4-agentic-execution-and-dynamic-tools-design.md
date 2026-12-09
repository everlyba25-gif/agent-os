# Thiết Kế Kỹ Thuật Giai Đoạn 4: Tối Ưu Hóa LLM Action Loop & Dynamic Tooling

- **Tác giả:** Antigravity Senior Software Architect
- **Ngày tạo:** 2026-10-12
- **Trạng thái:** Sẵn sàng phê duyệt (Draft Approved)
- **Hệ thống liên quan:** `src/api/prompt_builder.py`, `src/agents/tool_scoper.py`, `src/api/tools/`, `src/agents/harness.py`, `src/agents/runner.py`, `src/agents/action_guard.py`, `src/api/chat/execution.py`
- **Tài liệu nền tảng:**
  - `docs/plans/2026-10-12-agent-os-architecture-and-ux-refactoring-proposal.md`
  - `docs/superpowers/specs/2026-10-12-phase-1-sidebar-and-workforce-unification-design.md`
  - `docs/superpowers/specs/2026-10-12-phase-2-backend-core-and-api-standardization-design.md`
  - `docs/superpowers/specs/2026-10-12-phase-3-dual-pane-workspace-design.md`

---

## 1. BỐI CẢNH & PHÂN TÍCH VẤN ĐỀ CỐT LÕI (CONTEXT & PROBLEM STATEMENT)

Sau khi hoàn thành 3 giai đoạn đầu tiên:
- **Giai đoạn 1:** Tinh gọn Sidebar và Hợp nhất Giao diện Quản trị Agent (`WorkforceStudio`).
- **Giai đoạn 2:** Tái cấu trúc Backend Core sang Layered Repositories và chuẩn hóa API `/api/v1/`.
- **Giai đoạn 3:** Triển khai Dual-Pane Workspace (Chat + Living Canvas) với đồng bộ 2 chiều.

Agent-OS đã có giao diện hiện đại và kiến trúc tầng dữ liệu vững chắc. Tuy nhiên, **trái tim thực thi của Agent (LLM Action Loop & Tool Calling)** vẫn đang gánh chịu 4 vấn đề kỹ thuật lớn:

### 1.1. Bùng nổ Prompt với 14 Mệnh Lệnh Tiêu Cực (Prompt Bloat & Shouting Rules)
- File `src/api/prompt_builder.py` chứa danh sách 14 quy tắc viết hoa toàn bộ (`CẤM`, `BẮT BUỘC`, `TUYỆT ĐỐI KHÔNG`, `FAME COMPLETION DISCIPLINE`...).
- **Hệ quả kỹ thuật:** 
  - Tốn hơn 2.500 token cố định cho mỗi lượt gọi LLM chỉ để "năn nỉ/đe dọa" mô hình không làm sai.
  - Các nghiên cứu AI hàng đầu chỉ ra rằng khi prompt chứa quá nhiều mệnh lệnh phủ định tiêu cực (negative constraints), mô hình LLM suy giảm khả năng suy luận ngữ cảnh (contextual reasoning degradation) và dễ rơi vào trạng thái phòng thủ quá mức hoặc ảo giác tham số.
  - Việc dùng prompt để ép trạng thái là dấu hiệu của việc thiếu cơ chế kiểm soát trạng thái tất định (Deterministic State Guardrails) bằng mã lệnh.

### 1.2. Quá tải Công cụ (Tool Overload - 28 Tools Cố Định)
- Hiện tại, mảng `AGENT_TOOLS` trong `src/api/tools/__init__.py` gồm **28 tools khác nhau** (`read_file`, `write_file`, `terminal`, `web_search`, `image_generate`, `git_...`, `laya_...`, `review_space_page`, `create_kanban_task`...).
- Trong mọi lượt chat thông thường, toàn bộ 28 tool schemas này được tuần tự hóa (serialized) và gửi cùng request LLM.
- **Hệ quả kỹ thuật:**
  - Tiêu tốn thêm ~3.500 token định nghĩa tool trên mỗi request.
  - Tăng thời gian phản hồi (TTFT - Time To First Token) lên gấp 2-3 lần.
  - Gây ra "Choice Paralysis" (tê liệt lựa chọn): LLM dễ nhầm lẫn giữa các tool tương đồng (ví dụ: `write_file` vs `edit_space_page`, `web_search` vs `query_agent_documents`, `terminal` vs `sandbox_execute`).

### 1.3. Anti-Pattern: Regex Auto-Healing và Đoán Mò Tập Tin
- Trong `src/agents/runner.py`, hệ thống tồn tại hàm `auto_heal_missing_claimed_files`. Khi LLM tuyên bố "Tôi đã lưu file X" trong text mà thực tế chưa gọi tool `write_file`, hàm này dùng regex bóc tách tên file và cố gắng tự tạo file giả lập hoặc trỏ đường dẫn.
- **Hệ quả kỹ thuật:**
  - Che giấu lỗi thực thi thay vì giải quyết triệt để.
  - Gây nguy cơ ghi đè dữ liệu sai lệch hoặc tạo file rác trong workspace.
  - Cần được thay thế hoàn toàn bằng **Structured Tool Calling & Deterministic Action Verification**.

### 1.4. Cơ chế Cấp phát Tool Cứng Nhắc trong Harness
- Trong `src/agents/harness.py`, hàm `get_profile_tools()` chỉ kiểm tra cứng đúng một profile `book-writer`, các profile còn lại đều nhận toàn bộ 28 tools.
- Thiếu cơ chế phân bổ linh hoạt theo Policy của Agent (đã thiết kế ở Giai đoạn 1: `toolset_policy`) và ngữ cảnh phiên làm việc (Canvas vs Terminal vs Coding vs Research).

---

## 2. MỤC TIÊU & CHỈ SỐ KỸ THUẬT GIAI ĐOẠN 4 (PHASE 4 OBJECTIVES & TARGET METRICS)

1. **Giảm 60% Token Chi Phí Vận Hành (Cost & Latency Optimization):**
   - Giảm lượng token của System Prompt từ ~2.500 tokens xuống dưới **750 tokens**.
   - Giảm lượng token của Tool Schemas từ ~3.500 tokens xuống **800 - 1.200 tokens** tùy theo từng miền tác vụ.
2. **Cơ chế Phân Bổ Công Cụ Động (Dynamic Tool Scoping Engine):**
   - Xây dựng module `src/agents/tool_scoper.py` để phân loại và cấp phát tập tool tối thiểu nhưng đủ dùng (Minimal Sufficient Toolset) theo:
     - Quyền hạn của Agent (`toolset_policy`).
     - Bề mặt thực thi (`surface`: Chat, Living Canvas, Kanban, Cron, Workflow).
     - Ý định tác vụ người dùng (Writing, Coding, Research, Ops, General).
3. **Thay Thế Regex Auto-Healing bằng Deterministic Action Guardrails:**
   - Xây dựng `src/agents/action_guard.py` để xác thực tính trung thực của phản hồi LLM.
   - Nếu LLM khẳng định đã hoàn thành/ghi file mà lịch sử bước (`steps`) chưa gọi tool tương ứng: Intercept ngay tại tầng runner và phát tín hiệu retry có cấu trúc cho LLM, dứt điểm hiện tượng ảo giác completion.
4. **Bảo Toàn Tính Ổn Định & Tương Thích Ngược 100% (Zero Regression):**
   - Đảm bảo tất cả các profile hiện có (`default`, `book-writer`, `coder`, `researcher`, AI employees) và các luồng tác vụ (Kanban, Crons, Living Spaces) tiếp tục chạy chính xác 100%.

---

## 3. KIẾN TRÚC TỔNG THỂ GIAI ĐOẠN 4 (SYSTEM ARCHITECTURE)

```
                                  USER REQUEST
                                       │
                                       ▼
                     ┌──────────────────────────────────┐
                     │       Dynamic Tool Scoper        │
                     │    (src/agents/tool_scoper.py)   │
                     ├──────────────────────────────────┤
                     │ 1. Agent Toolset Policy Check    │
                     │ 2. Surface Context Resolution    │
                     │ 3. Intent & Domain Classification│
                     └─────────────────┬────────────────┘
                                       │ Scoped Toolset (4 - 8 tools)
                                       ▼
                     ┌──────────────────────────────────┐
                     │    Streamlined Prompt Builder    │
                     │   (src/api/prompt_builder.py)    │
                     ├──────────────────────────────────┤
                     │ • Clean Affirmative Instructions │
                     │ • Concise Tool Usage Directives  │
                     │ • Byte-Stable Prefix Caching     │
                     └─────────────────┬────────────────┘
                                       │ Prompt + Scoped Schemas
                                       ▼
                     ┌──────────────────────────────────┐
                     │          LLM Invocation          │
                     │     (LangChain / Model Hub)      │
                     └─────────────────┬────────────────┘
                                       │ Action / Tool Call / Text
                                       ▼
                     ┌──────────────────────────────────┐
                     │    Deterministic Action Guard    │
                     │    (src/agents/action_guard.py)  │
                     ├──────────────────────────────────┤
                     │ • Verify Actual Tool Invocations │
                     │ • Intercept Fake Claims          │
                     │ • Context Overflow Spilling Guard│
                     └─────────────────┬────────────────┘
                                       │ Verified Result
                                       ▼
                               FINAL RESPONSE
```

---

## 4. CHI TIẾT THIẾT KẾ CÁC THÀNH PHẦN CỐT LÕI

### 4.1. Dynamic Tool Scoper (`src/agents/tool_scoper.py`)

#### 4.1.1. Phân nhóm Công cụ theo Miền Nghiệp Vụ (Domain Toolsets)

Tách 28 công cụ thành 5 nhóm chức năng chuyên biệt:

```python
# 1. CORE TOOLS: Luôn có mặt để ghi nhớ và tra cứu kỹ năng
CORE_TOOLS = [
    "read_skill",
    "run_skill",
    "update_memory",
    "memory",
]

# 2. WRITING & CANVAS TOOLS: Soạn thảo, biên tập, xử lý tài liệu Spaces & sáng tạo
WRITING_TOOLS = [
    "read_space_page",
    "edit_space_page",
    "review_space_page",
    "list_spaces",
    "list_space_pages",
    "image_generate",
    "web_search",
]

# 3. CODING & EXECUTION TOOLS: Lập trình, sandbox, git và quản lý tệp mã nguồn
CODING_TOOLS = [
    "read_file",
    "write_file",
    "terminal",
    "sandbox_execute",
    "git_create_branch_and_commit",
    "git_generate_pr_summary",
]

# 4. RESEARCH & KNOWLEDGE TOOLS: Khai phá dữ liệu web, trích xuất và tra cứu tri thức
RESEARCH_TOOLS = [
    "web_search",
    "web_extract",
    "query_agent_documents",
    "read_file",
    "write_file",
    "read_space_page",
]

# 5. OPERATIONS & PIPELINE TOOLS: Điều phối công việc Kanban, Cron, Workflows và Laya gates
OPERATIONS_TOOLS = [
    "create_kanban_task",
    "create_cron_task",
    "run_workflow",
    "request_clarification",
    "laya_guardrail",
    "laya_classify",
    "laya_score_urgency",
    "laya_condition_gate",
]
```

#### 4.1.2. Thuật toán Phân giải Danh mục Công cụ (Resolution Hierarchy)

```python
def resolve_tools_for_request(
    agent_policy: Optional[List[str]] = None,
    surface: str = "chat",
    message_intent: Optional[str] = None,
    user_prompt: str = ""
) -> List[Any]:
    """
    Quy trình phân giải danh mục tool tối ưu:
    1. Nếu Agent có cấu hình `toolset_policy` cụ thể (ví dụ: chỉ cho phép writing):
       -> Trả về giao của policy với danh bạ tool thực tế.
    2. Nếu bề mặt thực thi chuyên biệt:
       - surface == 'canvas' -> CORE + WRITING
       - surface == 'kanban_coder' -> CORE + CODING
       - surface == 'kanban_researcher' -> CORE + RESEARCH
       - surface == 'cron' -> PROFILE_CRON tools
    3. Phân tích ý định nhanh từ `user_prompt`:
       - Tác vụ lập trình/git/terminal -> CORE + CODING + RESEARCH
       - Tác vụ viết sách/bài viết/space -> CORE + WRITING + RESEARCH
       - Tác vụ điều phối/kanban/cron -> CORE + OPERATIONS
    4. Mặc định (General Chat):
       -> CORE + WRITING + CODING_BASIC (read/write) + RESEARCH
       (Chỉ khoảng 8 - 10 tools thay vì 28 tools, loại bỏ hoàn toàn laya_* và git_* không cần thiết).
    """
```

---

### 4.2. Tinh Gọn System Prompt (`src/api/prompt_builder.py`)

#### 4.2.1. Loại bỏ Hoàn toàn 14 Mệnh Lệnh Viết Hoa Tiêu Cực
- Thay thế các đoạn văn gắt gao ("CẤM", "BẮT BUỘC", "TUYỆT ĐỐI KHÔNG") bằng các nguyên tắc tích cực, ngắn gọn, súc tích (Affirmative Behavioral Contract).

#### 4.2.2. Cấu trúc Prompt Chuẩn Mới (Tiered System Prompt V2)

```
[STABLE TIER - Byte-Stable for Prefix Caching]
1. Identity: "You are Agent OS, an intelligent operating system designed to collaborate with users seamlessly."
2. Core Interaction Principles:
   - Always respond and think in Vietnamese unless explicitly requested otherwise.
   - Use direct action execution via tools when tasks require external effects (creating files, searching web, editing spaces).
   - Use clean Markdown formatting, and output valid Mermaid / Recharts configs when visualizing structures or data.
3. Focused Tool Directives (Chỉ mô tả ngắn gọn cách gọi các tools đang được nạp).

[CONTEXT TIER]
- Persisted System Memory (MEMORY.md).
- User Profile & Preferences (USER.md).
- Active Agent Soul (nếu có override).

[VOLATILE TIER]
- Conversation Date (YYYY-MM-DD).
- Session ID & Active Model.
```

---

### 4.3. Deterministic Action Guard (`src/agents/action_guard.py`)

#### 4.3.1. Loại bỏ `auto_heal_missing_claimed_files`
- Không cho phép hệ thống tự ý dùng regex để đoán file và tạo nội dung text bừa bãi.
- Nếu LLM không gọi tool, hệ thống phải phát hiện và xử lý chính xác tại điểm thực thi.

#### 4.3.2. Cơ chế Xác thực Thực Thi Tất Định (Execution Verification Protocol)

```python
class ActionExecutionGuard:
    @staticmethod
    def verify_turn_completion(
        llm_output: str,
        user_input: str,
        execution_steps: List[Tuple[Any, Any]],
        scoped_tool_names: List[str]
    ) -> ActionVerificationResult:
        """
        Kiểm tra:
        1. Phản hồi có phải raw unparsed JSON không?
        2. Phản hồi có tự nhận đã ghi file / lưu kết quả trong khi steps rỗng (0 tools executed) không?
        3. Phản hồi có viện dẫn file kết quả mới nhưng file chưa từng được ghi bởi tool trong lượt này không?
        
        Nếu vi phạm:
        - Trả về is_valid=False cùng retry_prompt có cấu trúc để Runner tự động yêu cầu LLM gọi đúng tool trong lượt kế tiếp.
        """
```

#### 4.3.3. Tích hợp Tool Result Guard (Spillover Defense)
- Tận dụng `src/agents/tool_result_guard.py`: Khi kết quả trả về của một tool vượt quá `MAX_TOOL_INLINE_CHARS` (mặc định 2.500 ký tự), nội dung đầy đủ được lưu vào `temp/tool_results/<session_id>/...` và thay thế bằng bản tóm lược head/tail sạch sẽ, triệt tiêu nguy cơ context window explosion.

---

### 4.4. Tối Ưu Hóa Vòng Lặp Runner (`src/agents/runner.py` & `src/api/chat/execution.py`)

1. **Ráp nối Tool Scoper vào Chat Execution:**
   - Trong `src/api/chat/execution.py`, thay vì gọi `get_profile_tools()`, hệ thống gọi `resolve_tools_for_request(agent_policy=..., surface=..., user_prompt=message)`.
2. **Khai trừ code rác:**
   - Xóa bỏ định nghĩa và các lời gọi `auto_heal_missing_claimed_files` trong `src/agents/runner.py`.
   - Cập nhật các test suite liên quan đến auto-heal (`tests/test_auto_heal_security.py`) sang kiểm thử `ActionExecutionGuard`.
3. **Grace Summary khi hết lượt (Hermes-Style):**
   - Giữ vững và hoàn thiện cơ chế Grace Summary khi đạt `max_iterations`, bảo đảm người dùng luôn nhận được tóm tắt mạch lạc về những gì đã làm và bước tiếp theo.

---

## 5. THIẾT KẾ DỮ LIỆU & GIAO DIỆN HÀM (API CONTRACTS & INTERFACES)

### 5.1. `src/agents/tool_scoper.py`

```python
from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass

@dataclass
class ToolScopeResult:
    tools: List[Any]
    tool_names: List[str]
    domain: str
    estimated_token_savings: int

def get_domain_tools(domain: str) -> List[Any]: ...
def classify_message_intent(prompt: str) -> str: ...
def scope_agent_tools(
    profile_name: Optional[str] = None,
    toolset_policy: Optional[List[str]] = None,
    surface: str = "chat",
    user_prompt: str = ""
) -> ToolScopeResult: ...
```

### 5.2. `src/agents/action_guard.py`

```python
@dataclass
class ActionGuardReport:
    is_valid: bool
    violation_type: Optional[str] = None  # 'FAKE_COMPLETION', 'UNPARSED_JSON', 'MISSING_FILE'
    retry_directive: Optional[str] = None
    sanitized_output: str = ""

def verify_and_guard_agent_action(
    output_text: str,
    user_input: str,
    steps: List[Any],
    session_id: str
) -> ActionGuardReport: ...
```

---

## 6. PHÂN TÍCH RỦI RO & GIẢI PHÁP PHÒNG NGỪA (RISK ASSESSMENT & MITIGATION)

| Rủi ro tiềm ẩn (Risk) | Khả năng | Tác động | Giải pháp ngăn chặn (Mitigation) |
| :--- | :---: | :---: | :--- |
| **Tool Scoping thiếu tool cần thiết (False Negative)**: Ví dụ người dùng đang chat thông thường đột nhiên yêu cầu "chạy lệnh terminal kiểm tra dung lượng ổ đĩa", nhưng scope chat không có `terminal`. | Trung bình | Cao | **Cơ chế Intent Keyword Escalation**: Phân tích regex/keywords nếu phát hiện từ khóa terminal, git, bash, hệ thống tự động mở rộng (escalate) sang `CODING_TOOLS`. Đồng thời luôn giữ `run_skill` và `read_skill` trong CORE_TOOLS. |
| **Ảnh hưởng đến các bài test cũ**: Các bài test kỳ vọng toàn bộ 28 tools sẵn sàng trong `AGENT_TOOLS`. | Thấp | Trung bình | `AGENT_TOOLS` gốc trong `src/api/tools/__init__.py` được giữ nguyên làm master registry; Tool Scoper chỉ filter lúc runtime khi gọi agent, không mutate `AGENT_TOOLS`. |
| **Mô hình fallback không hỗ trợ structured tool calling**: Một số mô hình nhỏ/local xử lý function calling kém. | Thấp | Trung bình | `ActionExecutionGuard` phát hiện raw JSON và tự động format lại chỉ dẫn rõ ràng để mô hình khắc phục ngay trong lượt kế tiếp. |
| **Xung đột SQLite khi chạy đa tác nhân**: Race condition khi nhiều subagent cùng ghi log vào DB. | Rất thấp | Cao | Đã được giải quyết triệt để ở Giai đoạn 2 thông qua `connection.py` với WAL mode và SQLite timeout 30s. |

---

## 7. KẾ HOẠCH BẢO ĐẢM CHẤT LƯỢNG (TESTING & VERIFICATION STRATEGY)

1. **Unit Tests cho `ToolScoper` (`tests/test_dynamic_tool_scoper.py`):**
   - Kiểm tra cấp phát đúng tập tool cho Writing, Coding, Research, Operations.
   - Kiểm tra Intent Classifier nhận diện đúng từ khóa code/file/canvas.
   - Xác nhận số lượng tools giảm từ 28 xuống còn 6-10 tools tùy miền.
2. **Unit Tests cho `PromptBuilder V2` (`tests/test_prompt_builder_v2.py`):**
   - Kiểm tra prompt không còn chứa 14 quy tắc viết hoa thô bạo.
   - Kiểm tra kích thước byte-stable prefix caching.
   - Xác nhận giảm dung lượng prompt > 50%.
3. **Unit Tests cho `ActionExecutionGuard` (`tests/test_action_execution_guard.py`):**
   - Kiểm tra chặn fake claim khi `steps = []`.
   - Kiểm tra cho phép hoàn thành khi tool `write_file` thực sự được gọi.
   - Kiểm tra cơ chế spillover tool output lớn > 2.500 ký tự.
4. **End-to-End Regression Test (`tests/test_phase4_e2e_regression.py`):**
   - Chạy kiểm thử trọn vẹn luồng Chat với dynamic tool scoping.
   - Đảm bảo 100% test backend (`pytest`) và test frontend (`vitest`) đều pass.

---

## 8. KẾT LUẬN & BƯỚC TIẾP THEO

Tài liệu thiết kế kỹ thuật Giai đoạn 4 cung cấp bản vẽ hoàn chỉnh để giải quyết dứt điểm nợ kỹ thuật cuối cùng của Agent-OS: **Tối ưu hóa vòng lặp thực thi của LLM, tinh gọn prompt, và áp dụng cơ chế Dynamic Tooling chuyên nghiệp**.

Sau khi tài liệu thiết kế này được xem xét, bước tiếp theo là lập **Kế hoạch Triển khai Chi tiết (Implementation Plan)** với các nhiệm vụ chia nhỏ theo phương thức **Subagent-Driven Development** và tiến hành hiện thực hóa với cam kết kiểm thử toàn diện trước khi bàn giao.
