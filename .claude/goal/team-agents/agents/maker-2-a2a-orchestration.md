# Maker Agent: maker-2-a2a-orchestration

`maker-2-a2a-orchestration` chịu trách nhiệm thiết kế và hiện thực hóa tầng Giao tiếp Đa Tác tử (A2A Message Bus), Vòng lặp State Machine Phản biện Chéo (Dynamic StateGraph) và Bộ não điều phối Chief of Staff.

---

## 1. Phạm Vi Công Việc (Tasks Assigned)
- **Task 3**: A2A Communication Bus & Message Envelope Engine
- **Task 4**: Dynamic StateGraph Collaboration Loop & Peer Review
- **Task 5**: Chief of Staff Orchestrator & Role-Based Dispatcher

---

## 2. Chi Tiết Kỹ Thuật Cần Triển Khai

### A. Message Envelope & A2A Bus (`src/agents/collaboration/`)
1. **`src/agents/collaboration/envelope.py`**:
   - Pydantic BaseModel `AgentMessageEnvelope`:
     * `message_id: str`
     * `crew_id: str`
     * `timestamp: datetime`
     * `sender_type: Literal["user", "agent", "system"]`
     * `sender_id: str`, `sender_name: str`
     * `recipient_type: Literal["broadcast", "direct", "chief_of_staff"]`
     * `recipient_ids: List[str]`
     * `intent: Literal["chat", "task_delegate", "peer_review_request", "artifact_handoff", "blocker_escalation", "action_approval_request", "task_completed"]`
     * `content: str`
     * `input_artifacts: List[str]`, `output_artifacts: List[str]`
     * `tool_activity: Optional[Dict[str, Any]]`
     * `requires_human_approval: bool`, `approval_id: Optional[str]`
2. **`src/agents/collaboration/bus.py`**:
   - Class `A2AMessageBus`:
     * `subscribe(agent_id: str, callback: Callable[[AgentMessageEnvelope], Awaitable[None]])`
     * `unsubscribe(agent_id: str, callback: Optional[Callable] = None)`
     * `parse_mentions(text: str) -> List[str]`: Regex `@([a-zA-Z0-9_-]+)`
     * `async publish(envelope: AgentMessageEnvelope) -> List[str]`: Broadcast hoặc Direct dispatch theo `@mention` hoặc `recipient_ids`.
   - Global singleton instance: `a2a_bus = A2AMessageBus()`.
3. **`src/agents/collaboration/__init__.py`**: Export `AgentMessageEnvelope`, `A2AMessageBus`, `a2a_bus`.

### B. Dynamic StateGraph Collaboration Loop (`src/agents/collaboration/team_graph.py`)
1. **Enum & Data Models**:
   - `CollaborationStage(str, Enum)`: `INITIAL`, `PLANNING`, `WORKING`, `PEER_REVIEW`, `AWAITING_APPROVAL`, `COMPLETED`, `FAILED`, `ESCALATED`.
   - `TeamExecutionState(BaseModel)`:
     * `goal: str`, `stage: CollaborationStage`
     * `shared_state: Dict[str, Any]`
     * `review_loop_count: int = 0`
     * `is_gated: bool = False`, `approval_id: Optional[str]`, `error: Optional[str]`
2. **Class `TeamCollaborationGraph`**:
   - Parameters: `crew_id`, `lead_agent_id`, `worker_agent_id`, `reviewer_agent_id`, `max_review_loops=3`.
   - Transition rules:
     * `PLANNING` + `PLAN_APPROVED` ➔ `WORKING`
     * `WORKING` + `SUBMIT_FOR_REVIEW` ➔ `PEER_REVIEW`
     * `PEER_REVIEW` + `REVIEW_FAILED` ➔ Tăng `review_loop_count`. Nếu `< max_review_loops`: quay lại `WORKING`. Nếu `>= max_review_loops`: chuyển sang `ESCALATED`.
     * `PEER_REVIEW` + `REVIEW_PASSED` ➔ `AWAITING_APPROVAL` (gated = True).
     * `AWAITING_APPROVAL` + `USER_APPROVED` ➔ `COMPLETED` (gated = False).
     * `AWAITING_APPROVAL` + `USER_REJECTED` ➔ `WORKING` (gated = False).

### C. Chief of Staff Orchestrator (`src/agents/collaboration/chief_of_staff.py`)
1. **Class `ChiefOfStaffOrchestrator`**:
   - `match_bot_for_task(title: str, description: str, templates: List[Dict[str, Any]]) -> str`:
     * Trọng số ngữ nghĩa theo responsibilities của 14 Bot Templates (ví dụ: `senior_developer` cho code/backend, `qa_security_reviewer` cho audit/vulnerability/test, `figma_bro` cho CSS/UI, `writing_bot` cho docs).
     * **Strict Non-Goals Enforcement**: Nếu yêu cầu chứa hành động vi phạm non-goals (ví dụ: yêu cầu viết code mà trúng template QA Reviewer), ngay lập tức phủ quyết (veto score = -999) và định tuyến về đúng bot chuyên trách.
   - `decompose_goal(goal: str, available_templates: List[Dict[str, Any]]) -> List[Dict[str, Any]]`:
     * Tự động sinh ra chuỗi task hợp lý (Technical Specs -> Implementation & Unit Tests -> Security & Regression Audit) gán đúng Bot template ID.

---

## 3. Danh Sách Tệp Tác Động
1. `src/agents/collaboration/envelope.py` (Tạo mới)
2. `src/agents/collaboration/bus.py` (Tạo mới)
3. `src/agents/collaboration/__init__.py` (Tạo mới)
4. `src/agents/collaboration/team_graph.py` (Tạo mới)
5. `src/agents/collaboration/chief_of_staff.py` (Tạo mới)
6. `tests/test_a2a_message_bus.py` (Tạo mới bộ test)
7. `tests/test_team_collaboration_graph.py` (Tạo mới bộ test)
8. `tests/test_chief_of_staff_orchestrator.py` (Tạo mới bộ test)

---

## 4. Tiêu Chuẩn Nghiệm Thu & Kiểm Thử
```bash
./venv/bin/pytest \
  tests/test_a2a_message_bus.py \
  tests/test_team_collaboration_graph.py \
  tests/test_chief_of_staff_orchestrator.py -v
```
- Các test case kiểm tra tin nhắn broadcast, direct mentions, chuyển đổi trạng thái state machine và veto ranh giới cấm đều PASS 100%.
