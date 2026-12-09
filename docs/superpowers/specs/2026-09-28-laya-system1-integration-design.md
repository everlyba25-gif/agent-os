# Design Specification: Laya System 1 Non-Autoregressive Decision Engine Integration

- **Date:** 2026-09-28
- **Status:** Approved for Implementation
- **Target Repository:** `agent-os` (`/Users/dmhoang/.gemini/antigravity/scratch/agent-os`)
- **Upstream Engine:** `laya` (`/Users/dmhoang/laya`)

---

## 1. Executive Summary & Objective

In cognitive architectures (Kahneman dual-process theory):
- **System 1 (Laya):** Fast, instinctive, non-autoregressive decision model (~30-70ms, single forward pass, zero token generation overhead, calibrated confidence).
- **System 2 (Agent-OS):** Deliberate, autoregressive multi-agent execution (DeepSeek/Claude/GPT, ReAct loops, tool execution, multi-step planning).

The objective is to integrate `laya` as an **In-Process ONNX Runtime INT8 Engine** into `agent-os` to eliminate expensive, slow LLM queries and fragile keyword heuristics in high-frequency decision paths:
1. **Gateway Triage:** Fast classification of inbound requests (Telegram/Console) to assign the right AI Employee (`emp_lead_pm`, `emp_researcher`, `emp_developer`, `emp_qa`) and urgency score.
2. **Workflow DAG & StateGraph Fast Gate:** Fast boolean and multi-choice condition evaluation without invoking heavy autoregressive LLMs or naive substring matching.
3. **Independent Proof-of-Concept (PoC):** Standalone validation and benchmark script running on Intel Mac CPU.

---

## 2. Architecture & Component Design

```
                     [Incoming Input / Telegram Webhook / DAG Edge]
                                           │
                                           ▼
                    ┌─────────────────────────────────────────────┐
                    │          src/agents/laya_engine.py          │
                    │   (In-Process ONNX Runtime INT8 Engine)     │
                    │  Checkpoint: laya-multilingual (mmBERT)     │
                    │        RAM Footprint: ~500MB - 700MB        │
                    │        Latency: ~40ms - 80ms on CPU         │
                    └──────────────────────┬──────────────────────┘
                                           │ Single Forward Pass
                      ┌────────────────────┴────────────────────┐
                      ▼                                         ▼
           [High Confidence (≥ 0.75)]               [Low Confidence (< 0.75)]
                      │                                         │
      ┌───────────────┴───────────────┐                         ▼
      ▼                               ▼               ┌───────────────────┐
【Gateway Triage】             【Workflow Router】        │ System 2 Fallback │
- Select Employee             - Evaluate Boolean Gate │ (DeepSeek/Claude) │
- Score Urgency (1-5)         - QA Verdict (PASS/FAIL)│ Full LLM Prompt   │
- Create Kanban Task          - Transition StateGraph └───────────────────┘
```

### 2.1 Core Module: `src/agents/laya_engine.py`

- **Class:** `LayaEngine` (Singleton pattern, thread-safe).
- **Engine Backbone:** ONNX Runtime using quantized INT8 weights of `convaiinnovations/laya-multilingual`.
- **Primary Methods:**
  - `classify_intent(text: str, candidates: Dict[str, str], min_confidence: float = 0.75) -> Dict[str, Any]`
  - `evaluate_condition(context: str, condition: str, min_confidence: float = 0.75) -> Dict[str, Any]`
  - `score_urgency(text: str) -> Dict[str, Any]`
- **Graceful Fallback:** If ONNX files or dependencies are uninitialized, gracefully log warnings and defer to System 2 without crashing the host process.

### 2.2 Integration 1: Gateway Triage (`src/gateway/router.py`)

- **Current State:** Telegram webhook hardcodes `assigned_agent="coder"`.
- **Target Behavior:**
  1. Telegram incoming message `text` is passed to `LayaEngine.classify_intent`:
     - `emp_lead_pm`: Planning, sprint breakdown, architecture design, backlog management.
     - `emp_developer`: Coding, bug fixing, script execution, refactoring, CLI tasks.
     - `emp_researcher`: Deep search, documentation review, market/tech benchmarking, synthesis.
     - `emp_qa`: Code review, security auditing, test verification, regression validation.
  2. Urgent scoring assigns task priority (`low`, `medium`, `urgent`, `critical`).
  3. `memory_db.add_kanban_task` creates task with appropriate `assigned_agent` and priority.

### 2.3 Integration 2: Workflow DAG & StateGraph Fast Gate

- **Location A: `src/agents/workflows/router.py` (`call_fast_router_llm`):**
  - Before invoking `llm.invoke(...)`, test condition via `LayaEngine.evaluate_condition(upstream_ctx, condition)`.
  - If confidence is high (`low_confidence == False`), return `{"decision": decision, "reason": "Laya System 1 decision (calibrated)", "latency_ms": ...}`.
  - If confidence is low, fall back seamlessly to System 2 `llm.invoke(...)`.
- **Location B: `src/agents/state_graph.py` (Conditional Edges):**
  - Replace naive heuristic (`"fail" in lower_out or "không đạt" in lower_out`) with semantic classification:
    - `"PASS"`: Tests passed, criteria met, deliverable accepted.
    - `"FAIL"`: Failures, errors, missing requirements, rework needed.

### 2.4 Integration 3: Proof-of-Concept Suite (`scratch/poc_laya_agent_os.py`)

- Standalone executable script to verify:
  1. Initialization and RAM consumption of ONNX runtime on macOS x86_64.
  2. Latency benchmark across English and Vietnamese samples.
  3. Accuracy on ambiguous sentences (e.g. negations: "No failures encountered").
  4. Fallback trigger test with intentionally ambiguous input.

---

## 3. Hardware & Runtime Compatibility

- **Hardware Target:** MacBook Air (Intel Core i5, 8GB RAM).
- **Execution Mode:** CPU-based ONNX Runtime (`onnxruntime` or `onnxruntime-openvino`).
- **Dependencies:**
  - `onnxruntime>=1.16.0`
  - `transformers>=4.48.0`
  - `huggingface_hub`
  - `numpy`
- **Memory Constraint:** Maximum memory footprint allocated to Laya runtime: `< 800MB`.

---

## 4. Verification & Testing Strategy

1. **PoC Execution:** Run `scratch/poc_laya_agent_os.py` and ensure average inference time `< 100ms` and correct routing across all 5 test scenarios.
2. **Unit Tests:** Add `tests/test_laya_engine.py` covering:
   - Gateway triage decision accuracy.
   - Workflow router fallback upon low confidence.
   - Edge condition evaluation in StateGraph.
3. **Integration Test:** Trigger a simulated Telegram webhook and verify Kanban card reflects the dynamically assigned AI employee.
