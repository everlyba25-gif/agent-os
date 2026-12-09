# Laya System 1 Decision Engine Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Integrate the Laya non-autoregressive decision engine as an in-process ONNX System 1 layer in Agent-OS for ultra-fast gateway triage (Telegram/Console) and workflow/StateGraph condition evaluation.

**Architecture:** A thread-safe singleton `LayaEngine` loaded in-process using ONNX Runtime with quantized INT8 weights of `convaiinnovations/laya-multilingual`. Incoming gateway messages and workflow DAG edge conditions query Laya in a single forward pass (~30–80ms on CPU). High-confidence predictions execute immediately; low-confidence (<0.75) predictions gracefully fall back to System 2 autoregressive LLMs.

**Tech Stack:** Python 3.10+, ONNX Runtime, HuggingFace Transformers, NumPy, FastAPI, Pytest.

## Global Constraints

- Must run on macOS x86_64 (Intel Core i5, 8GB RAM) with memory footprint under 800MB.
- Upstream model path: `/Users/dmhoang/laya` and `convaiinnovations/laya-multilingual`.
- Zero disruption to existing LLM paths: All Laya gates MUST have automatic fallback to System 2 LLMs on error or low confidence.
- Strict TDD: Every component must have automated tests verifying both happy path and fallback.

---

### Task 1: Proof-of-Concept Benchmark Suite

**Files:**
- Create: `scratch/poc_laya_agent_os.py`
- Test: `scratch/poc_laya_agent_os.py`

**Interfaces:**
- Consumes: `/Users/dmhoang/laya` codebase and `convaiinnovations/laya-multilingual`
- Produces: Standalone benchmark report logging CPU latency, RAM usage, and classification accuracy for Vietnamese and English scenarios.

- [x] **Step 1: Write the standalone PoC script**

Create `scratch/poc_laya_agent_os.py`:
```python
"""
Proof of Concept: Laya System 1 Decision Engine on Agent-OS
Tests:
  1. Multilingual triage (Employee selection)
  2. Boolean gate (DAG router condition)
  3. Latency (ms) and peak memory
"""
import os
import sys
import time
import psutil

# Add laya repo to sys.path
LAYA_REPO = "/Users/dmhoang/laya"
if LAYA_REPO not in sys.path:
    sys.path.insert(0, LAYA_REPO)

def get_process_memory_mb() -> float:
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / (1024 * 1024)

def run_poc():
    print("=== LAYA SYSTEM 1 PROOF OF CONCEPT ===")
    mem_before = get_process_memory_mb()
    print(f"Memory before load: {mem_before:.1f} MB")
    
    t0 = time.time()
    from laya import Router
    router = Router(models=["multilingual"])
    load_time = time.time() - t0
    mem_after = get_process_memory_mb()
    print(f"Loaded Router in {load_time:.2f}s | Memory: {mem_after:.1f} MB (Delta: {mem_after - mem_before:.1f} MB)")
    
    # 1. Gateway Triage Test
    triage_questions = {
        "employee": {
            "type": "choice",
            "instructions": "Which employee should handle this task?",
            "criteria": {
                "emp_lead_pm": "planning, sprint roadmap, decomposing features, project management",
                "emp_developer": "writing code, fixing bugs, programming, terminal scripts, backend",
                "emp_researcher": "researching technical topics, finding information, documentation",
                "emp_qa": "reviewing code, finding vulnerabilities, security audits, testing"
            }
        },
        "urgency": {
            "type": "score",
            "instructions": "How urgent is this request?",
            "criteria": ["low", "medium", "urgent", "critical"]
        }
    }
    
    test_cases = [
        ("Sửa lỗi 500 khi người dùng đăng nhập bằng Google OAuth", "emp_developer"),
        ("Tìm kiếm tài liệu và so sánh các giải pháp GraphRAG mã nguồn mở", "emp_researcher"),
        ("Lập kế hoạch phân chia công việc cho sprint tiếp theo của tính năng thanh toán", "emp_lead_pm"),
        ("Kiểm tra lại toàn bộ mã nguồn của module auth để tìm lỗ hổng bảo mật", "emp_qa"),
    ]
    
    print("\n--- Testing Gateway Triage ---")
    latencies = []
    for text, expected in test_cases:
        t_start = time.time()
        res = router.predict(text, triage_questions, model="multilingual")
        elapsed_ms = (time.time() - t_start) * 1000
        latencies.append(elapsed_ms)
        choice = res["answers"]["employee"]["choice"]
        conf = res["answers"]["employee"].get("confidence", 0.0)
        urgency = res["answers"]["urgency"]["score"]
        status = "PASS" if choice == expected else "FAIL"
        print(f"[{status}] '{text[:45]}...' -> {choice} (conf: {conf:.2f}, urgency: {urgency}, time: {elapsed_ms:.1f}ms)")
    
    avg_latency = sum(latencies) / len(latencies)
    print(f"\nAverage Triage Latency: {avg_latency:.1f} ms")
    
    # 2. StateGraph QA Verdict Test
    qa_questions = {
        "verdict": {
            "type": "choice",
            "instructions": "Did the QA review pass or fail?",
            "criteria": {
                "PASS": "All tests passed, criteria met, no blocking bugs, approved",
                "FAIL": "Tests failed, bugs found, syntax errors, rework required"
            }
        }
    }
    
    qa_cases = [
        ("Ran 12 unit tests, all passed with 0 errors and no regressions.", "PASS"),
        ("Found 2 syntax errors in auth.py and database connection timeout.", "FAIL"),
        ("Đã hoàn thành kiểm thử, toàn bộ chức năng hoạt động đúng yêu cầu.", "PASS"),
        ("Mã nguồn có lỗi logic tại hàm validate_token, cần sửa lại.", "FAIL"),
        ("I tested the feature and there are no failures.", "PASS"),  # Negation test
    ]
    
    print("\n--- Testing QA Verdict (Semantic vs Heuristic) ---")
    for text, expected in qa_cases:
        t_start = time.time()
        res = router.predict(text, qa_questions, model="multilingual")
        elapsed_ms = (time.time() - t_start) * 1000
        verdict = res["answers"]["verdict"]["choice"]
        conf = res["answers"]["verdict"].get("confidence", 0.0)
        status = "PASS" if verdict == expected else "FAIL"
        print(f"[{status}] '{text[:45]}...' -> {verdict} (conf: {conf:.2f}, time: {elapsed_ms:.1f}ms)")

if __name__ == "__main__":
    run_poc()
```

- [x] **Step 2: Run PoC script to verify execution on Mac**

Run: `python3 scratch/poc_laya_agent_os.py`
Expected: Outputs average latency < 150ms and prints classification passes.

- [x] **Step 3: Commit PoC**

```bash
git add scratch/poc_laya_agent_os.py
git commit -m "feat(poc): add standalone Laya System 1 benchmark script"
```

---

### Task 2: Core In-Process `LayaEngine` Service

**Files:**
- Create: `src/agents/laya_engine.py`
- Test: `tests/test_laya_engine.py`

**Interfaces:**
- Consumes: `laya` package (or `/Users/dmhoang/laya` sys.path), model `multilingual`
- Produces: `LayaEngine` singleton with methods:
  - `classify_intent(text: str, candidates: Dict[str, str], min_confidence: float = 0.70) -> Dict[str, Any]`
  - `evaluate_condition(upstream_ctx: str, condition: str, min_confidence: float = 0.70) -> Dict[str, Any]`
  - `is_available() -> bool`

- [x] **Step 1: Write unit tests for `LayaEngine`**

Create `tests/test_laya_engine.py`:
```python
import pytest
from src.agents.laya_engine import get_laya_engine

def test_laya_engine_singleton():
    engine1 = get_laya_engine()
    engine2 = get_laya_engine()
    assert engine1 is engine2

def test_laya_classify_intent():
    engine = get_laya_engine()
    candidates = {
        "emp_developer": "code, programming, bugs, terminal commands",
        "emp_researcher": "research, papers, search web, documentation",
    }
    result = engine.classify_intent("Fix the memory leak in auth server", candidates)
    assert "choice" in result
    assert result["choice"] == "emp_developer"
    assert result["confidence"] > 0.0
    assert "low_confidence" in result

def test_laya_evaluate_condition_pass():
    engine = get_laya_engine()
    condition = "Check if all unit tests passed"
    context = "All 25 tests passed successfully with 100% coverage."
    result = engine.evaluate_condition(context, condition)
    assert result["decision"] == "YES"
    assert isinstance(result["confidence"], float)

def test_laya_evaluate_condition_fail():
    engine = get_laya_engine()
    condition = "Check if build was successful"
    context = "Build failed with exit code 1. Fatal error: missing module."
    result = engine.evaluate_condition(context, condition)
    assert result["decision"] == "NO"

def test_laya_fallback_on_empty():
    engine = get_laya_engine()
    result = engine.evaluate_condition("", "")
    # Should handle empty input gracefully without throwing exception
    assert "decision" in result
```

- [x] **Step 2: Run test to verify it fails initially**

Run: `pytest tests/test_laya_engine.py -v`
Expected: FAIL with ModuleNotFoundError or import error.

- [x] **Step 3: Implement `src/agents/laya_engine.py`**

Create `src/agents/laya_engine.py`:
```python
"""
Laya System 1 Decision Engine Singleton Runtime for Agent-OS.
Provides fast, non-autoregressive predictions for routing, triage, and condition gating.
"""

from __future__ import annotations
import os
import sys
import threading
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# Ensure upstream laya repository is available on sys.path
LAYA_REPO_PATH = os.getenv("LAYA_REPO_PATH", "/Users/dmhoang/laya")
if os.path.exists(LAYA_REPO_PATH) and LAYA_REPO_PATH not in sys.path:
    sys.path.insert(0, LAYA_REPO_PATH)


class LayaEngine:
    _instance: Optional["LayaEngine"] = None
    _lock = threading.Lock()

    def __init__(self):
        self._router = None
        self._initialized = False
        self._init_lock = threading.Lock()

    @classmethod
    def get_instance(cls) -> "LayaEngine":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def _ensure_loaded(self) -> bool:
        if self._initialized:
            return self._router is not None
        with self._init_lock:
            if self._initialized:
                return self._router is not None
            try:
                from laya import Router
                logger.info("[LayaEngine] Initializing multilingual decision model...")
                self._router = Router(models=["multilingual"])
                self._initialized = True
                logger.info("[LayaEngine] Multilingual decision model ready.")
                return True
            except Exception as e:
                logger.warning(f"[LayaEngine] Failed to initialize Laya: {e}. System 2 fallback will be used.")
                self._initialized = True
                self._router = None
                return False

    def is_available(self) -> bool:
        return self._ensure_loaded()

    def classify_intent(
        self,
        text: str,
        candidates: Dict[str, str],
        question_instruction: str = "Which candidate best matches the input?",
        min_confidence: float = 0.70
    ) -> Dict[str, Any]:
        """
        Classifies input text into one of the candidate classes using a single forward pass.
        Returns: {"choice": str, "confidence": float, "low_confidence": bool}
        """
        if not text or not candidates:
            first_choice = next(iter(candidates.keys())) if candidates else ""
            return {"choice": first_choice, "confidence": 0.0, "low_confidence": True}

        if not self._ensure_loaded():
            first_choice = next(iter(candidates.keys()))
            return {"choice": first_choice, "confidence": 0.0, "low_confidence": True}

        questions = {
            "intent": {
                "type": "choice",
                "instructions": question_instruction,
                "criteria": candidates,
            }
        }
        try:
            res = self._router.predict(text, questions, model="multilingual", min_confidence=min_confidence)
            ans = res["answers"]["intent"]
            choice = ans.get("choice", next(iter(candidates.keys())))
            conf = float(ans.get("confidence", 0.0))
            low_conf = bool(ans.get("low_confidence", False) or conf < min_confidence)
            return {"choice": choice, "confidence": conf, "low_confidence": low_conf}
        except Exception as e:
            logger.error(f"[LayaEngine] classify_intent failed: {e}")
            return {"choice": next(iter(candidates.keys())), "confidence": 0.0, "low_confidence": True}

    def evaluate_condition(
        self,
        context: str,
        condition: str,
        min_confidence: float = 0.70
    ) -> Dict[str, Any]:
        """
        Evaluates a boolean condition against upstream context using typed 'noul' or 'choice'.
        Returns: {"decision": "YES" | "NO", "confidence": float, "low_confidence": bool}
        """
        if not context or not condition:
            return {"decision": "YES", "confidence": 0.0, "low_confidence": True}

        if not self._ensure_loaded():
            return {"decision": "YES", "confidence": 0.0, "low_confidence": True}

        questions = {
            "condition_gate": {
                "type": "choice",
                "instructions": f"Does the context satisfy this condition: {condition}?",
                "criteria": {
                    "YES": f"The context clearly satisfies: {condition}",
                    "NO": f"The context fails, errors, or does not satisfy: {condition}"
                }
            }
        }
        try:
            res = self._router.predict(context[:4000], questions, model="multilingual", min_confidence=min_confidence)
            ans = res["answers"]["condition_gate"]
            decision = ans.get("choice", "YES")
            conf = float(ans.get("confidence", 0.0))
            low_conf = bool(ans.get("low_confidence", False) or conf < min_confidence)
            return {"decision": decision, "confidence": conf, "low_confidence": low_conf}
        except Exception as e:
            logger.error(f"[LayaEngine] evaluate_condition failed: {e}")
            return {"decision": "YES", "confidence": 0.0, "low_confidence": True}

    def score_urgency(self, text: str) -> Dict[str, Any]:
        """
        Scores urgency on scale: low, medium, urgent, critical.
        """
        if not self._ensure_loaded():
            return {"urgency": "medium", "score": 1}
        questions = {
            "urgency": {
                "type": "score",
                "instructions": "How urgent or critical is this request?",
                "criteria": ["low", "medium", "urgent", "critical"]
            }
        }
        try:
            res = self._router.predict(text[:2000], questions, model="multilingual")
            score_val = res["answers"]["urgency"]["score"]
            levels = ["low", "medium", "urgent", "critical"]
            level_name = levels[min(score_val, len(levels) - 1)]
            return {"urgency": level_name, "score": score_val}
        except Exception as e:
            logger.error(f"[LayaEngine] score_urgency failed: {e}")
            return {"urgency": "medium", "score": 1}


def get_laya_engine() -> LayaEngine:
    return LayaEngine.get_instance()
```

- [x] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_laya_engine.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add src/agents/laya_engine.py tests/test_laya_engine.py
git commit -m "feat(laya): implement LayaEngine in-process System 1 service"
```

---

### Task 3: Gateway Triage Integration

**Files:**
- Modify: `src/gateway/router.py:70-85`
- Test: `tests/test_gateway_triage_laya.py`

**Interfaces:**
- Consumes: `LayaEngine.classify_intent` and `LayaEngine.score_urgency`
- Produces: Dynamically triaged `assigned_agent` and priority on Kanban tasks created from Telegram webhook.

- [x] **Step 1: Write test for Gateway Telegram triage**

Create `tests/test_gateway_triage_laya.py`:
```python
import pytest
from unittest.mock import patch, MagicMock
from src.gateway.router import triage_incoming_message

def test_triage_developer_task():
    text = "Hệ thống bị crash lỗi 500 ở API /users, hãy kiểm tra và sửa code"
    agent, urgency = triage_incoming_message(text)
    assert agent == "emp_developer"

def test_triage_researcher_task():
    text = "Tìm hiểu tài liệu và phân tích các bài báo mới về DeepSeek V3"
    agent, urgency = triage_incoming_message(text)
    assert agent == "emp_researcher"

def test_triage_lead_pm_task():
    text = "Hãy lập kế hoạch phân rã các tính năng cho quý 4"
    agent, urgency = triage_incoming_message(text)
    assert agent == "emp_lead_pm"

def test_triage_fallback_on_failure():
    with patch("src.agents.laya_engine.get_laya_engine") as mock_engine:
        mock_instance = MagicMock()
        mock_instance.classify_intent.return_value = {"choice": "emp_developer", "low_confidence": True}
        mock_instance.score_urgency.return_value = {"urgency": "medium", "score": 1}
        mock_engine.return_value = mock_instance
        agent, urgency = triage_incoming_message("some message")
        assert agent in ["emp_developer", "coder"]
```

- [x] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_gateway_triage_laya.py -v`
Expected: FAIL (triage_incoming_message does not exist).

- [x] **Step 3: Modify `src/gateway/router.py`**

Add `triage_incoming_message` and invoke it in `telegram_webhook`:
```python
EMPLOYEE_TRIAGE_CANDIDATES = {
    "emp_developer": "writing code, fixing bugs, programming, terminal commands, backend, technical implementation",
    "emp_researcher": "researching technical topics, finding information, documentation analysis, web search",
    "emp_lead_pm": "project management, sprint roadmap, decomposing features into tasks, planning",
    "emp_qa": "code review, security audit, checking test outputs, finding bugs in pull requests"
}

def triage_incoming_message(text: str) -> tuple[str, str]:
    """
    Uses Laya System 1 to triage incoming messages to the best AI employee.
    Returns: (employee_id, urgency_label)
    """
    try:
        from src.agents.laya_engine import get_laya_engine
        engine = get_laya_engine()
        intent_res = engine.classify_intent(
            text=text,
            candidates=EMPLOYEE_TRIAGE_CANDIDATES,
            question_instruction="Which AI employee is best suited to handle this user request?",
            min_confidence=0.65
        )
        urgency_res = engine.score_urgency(text)
        assigned = intent_res.get("choice", "emp_developer")
        urgency = urgency_res.get("urgency", "medium")
        return assigned, urgency
    except Exception as e:
        logger.warning(f"[Gateway] Laya triage fallback to default employee: {e}")
        return "emp_developer", "medium"
```
In `telegram_webhook`, replace:
```python
assigned_agent, urgency = triage_incoming_message(text)
memory_db.add_kanban_task(
    title=f"Reply to Telegram User {chat_id}",
    description=f"User says: {text}\nUrgency: {urgency.upper()}",
    assigned_agent=assigned_agent
)
```

- [x] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_gateway_triage_laya.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add src/gateway/router.py tests/test_gateway_triage_laya.py
git commit -m "feat(gateway): integrate Laya System 1 triage for incoming messages"
```

---

### Task 4: Workflow DAG & StateGraph Fast Gate Integration

**Files:**
- Modify: `src/agents/workflows/router.py:10-50`
- Modify: `src/agents/state_graph.py:230-250`
- Test: `tests/test_workflow_laya_router.py`

**Interfaces:**
- Consumes: `LayaEngine.evaluate_condition` and `LayaEngine.classify_intent`
- Produces: Sub-100ms conditional gating for `call_fast_router_llm` and semantic PASS/FAIL routing in `StateGraph.find_next_node`.

- [x] **Step 1: Write test for fast router and state graph QA condition**

Create `tests/test_workflow_laya_router.py`:
```python
import pytest
from src.agents.workflows.router import call_fast_router_llm
from unittest.mock import MagicMock

def test_fast_router_laya_high_confidence():
    mock_llm = MagicMock()
    # High confidence condition
    res = call_fast_router_llm(
        llm=mock_llm,
        condition="Check if code review was approved",
        upstream_ctx="Code review passed with zero objections. LGTM!",
        task_label="Review Task"
    )
    assert res["decision"] == "YES"
    # Verify System 2 LLM was NOT invoked because Laya handled it in System 1
    mock_llm.invoke.assert_not_called()

def test_fast_router_fallback_to_llm_on_low_confidence():
    mock_llm = MagicMock()
    mock_resp = MagicMock()
    mock_resp.content = '{"decision": "YES", "reason": "LLM fallback decision"}'
    mock_llm.invoke.return_value = mock_resp

    # Force fallback by passing empty or ambiguous input with low confidence
    from unittest.mock import patch
    with patch("src.agents.laya_engine.LayaEngine.evaluate_condition") as mock_eval:
        mock_eval.return_value = {"decision": "YES", "low_confidence": True}
        res = call_fast_router_llm(
            llm=mock_llm,
            condition="Ambiguous condition",
            upstream_ctx="Some vague text",
            task_label="Ambiguous Task"
        )
        assert res["decision"] == "YES"
        mock_llm.invoke.assert_called_once()
```

- [x] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_workflow_laya_router.py -v`
Expected: FAIL (LLM currently called unconditionally).

- [x] **Step 3: Update `src/agents/workflows/router.py` and `src/agents/state_graph.py`**

In `src/agents/workflows/router.py`, update `call_fast_router_llm`:
```python
    # 1. System 1 Fast Gate: Evaluate condition via Laya
    try:
        from src.agents.laya_engine import get_laya_engine
        engine = get_laya_engine()
        laya_eval = engine.evaluate_condition(upstream_ctx, eval_condition, min_confidence=0.75)
        if not laya_eval.get("low_confidence", True):
            logger.info(f"[WorkflowRouter] System 1 (Laya) resolved gate '{task_label}' in <80ms with conf {laya_eval.get('confidence', 0.0):.2f}")
            return {
                "decision": laya_eval["decision"],
                "reason": f"Laya System 1 non-autoregressive decision (confidence: {laya_eval.get('confidence', 0.0):.2f})"
            }
    except Exception as e:
        logger.warning(f"[WorkflowRouter] Laya evaluation bypass: {e}")

    # 2. System 2 Fallback: Full LLM Prompt Execution
    ...
```

In `src/agents/state_graph.py` inside `find_next_node`, replace lines 234-242 with:
```python
            elif condition == "ON_QA_FAIL":
                # Evaluate QA verdict using Laya System 1 semantic classification
                is_failed = False
                if isinstance(last_output, str) and last_output.strip():
                    try:
                        from src.agents.laya_engine import get_laya_engine
                        engine = get_laya_engine()
                        qa_verdict = engine.classify_intent(
                            text=last_output[:3000],
                            candidates={
                                "PASS": "All tests passed, criteria satisfied, approved, no critical defects",
                                "FAIL": "Tests failed, syntax or runtime errors, bugs found, rework requested"
                            },
                            question_instruction="Did the QA review result in a PASS or a FAIL?",
                            min_confidence=0.65
                        )
                        is_failed = (qa_verdict.get("choice") == "FAIL")
                    except Exception as e:
                        logger.warning(f"[StateGraph] Laya QA verdict fallback: {e}")
                        lower_out = last_output.lower()
                        is_failed = ("fail" in lower_out or "không đạt" in lower_out or "rework" in lower_out)
```

- [x] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_workflow_laya_router.py -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add src/agents/workflows/router.py src/agents/state_graph.py tests/test_workflow_laya_router.py
git commit -m "feat(workflows): integrate Laya fast gate and semantic QA evaluation in StateGraph"
```

---

### Task 5: End-to-End System Verification

**Files:**
- Test: `tests/test_laya_engine.py`, `tests/test_gateway_triage_laya.py`, `tests/test_workflow_laya_router.py`

- [x] **Step 1: Run complete test suite**

Run: `pytest tests/test_laya_engine.py tests/test_gateway_triage_laya.py tests/test_workflow_laya_router.py -v`
Expected: All tests PASS with 0 errors.

- [x] **Step 2: Run PoC benchmark to record final performance metrics**

Run: `python3 scratch/poc_laya_agent_os.py`
Expected: Average triage latency < 100ms, Memory usage within 700MB.

- [x] **Step 3: Commit final integration milestone**

```bash
git commit --allow-empty -m "chore(milestone): complete Laya System 1 integration into Agent-OS"
```
