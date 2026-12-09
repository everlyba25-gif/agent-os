# Laya Semantic Skills, Tool Plugins, and Prompt Processing Integration Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Integrate the Laya non-autoregressive decision engine (`/Users/dmhoang/laya`) into Agent-OS as a Semantic Skill Matcher/Loader, a LangChain Tool/Plugin Suite, and a high-speed prompt processing layer across Chatbot, Workflows, Cron jobs, Projects, and Kanban.

**Architecture:** 
1. **LayaSkillMatcher** in `src/skills/` uses Laya's single-forward-pass choice evaluation to semantically match Vietnamese and English prompts against dozens of skills in ~30ms, replacing fragile regex/keyword matching and dynamically preloading top skills.
2. **LayaToolSuite** in `src/api/tools/laya_tools.py` provides high-speed LangChain `@tool`s (`laya_guardrail`, `laya_classify`, `laya_score_urgency`, `laya_condition_gate`, `laya_shortlist_tools`) callable by any agent.
3. **Core Prompt Processing Pipeline** hooks into Chatbot (pre-flight guardrail & model router), Workflows (StateGraph fast gating), Cron jobs (batch stream triage), and Kanban (autonomous task assignment & DoD check).

**Tech Stack:** Python 3.10+, PyTorch/ONNX Runtime, HuggingFace Transformers (`convaiinnovations/laya-multilingual`), LangChain, FastAPI, Pytest.

## Global Constraints

- Upstream model path: `/Users/dmhoang/laya` and `convaiinnovations/laya-multilingual`.
- In-process memory footprint strictly under 800MB; single-query CPU latency < 60ms.
- High-confidence threshold $\ge 0.75$; all components must automatically fail-open / fall back to System 2 LLMs on error or low confidence without breaking chatbot or agent execution.
- Maintain full backward compatibility for existing skills, routers, and tools.
- Strict TDD: Every new component must have unit and integration tests.

---

### Task 1: Laya Semantic Skill Matcher & Dynamic Preloader

**Files:**
- Create: `src/skills/laya_skill_matcher.py`
- Modify: `src/skills/manager.py:206-256`
- Test: `tests/test_laya_skill_matcher.py`

**Interfaces:**
- Consumes: `src.agents.laya_engine.get_laya_engine()`, `src.skills.manager.SkillManager`
- Produces: 
  - `LayaSkillMatcher.match_skills(query: str, installed_skills: list, top_k: int = 3, min_confidence: float = 0.65) -> dict`
  - Returns `{"matched_skills": [str], "confidence": float, "scores": dict, "top_skill_to_preload": Optional[str]}`

- [ ] **Step 1: Write failing test for LayaSkillMatcher**

Create `tests/test_laya_skill_matcher.py`:
```python
import pytest
from src.skills.laya_skill_matcher import LayaSkillMatcher

def test_laya_skill_matcher_vietnamese_semantic():
    matcher = LayaSkillMatcher()
    sample_skills = [
        {"name": "web_search", "description": "Search the web for real-time news, articles, and documentation."},
        {"name": "code_executor", "description": "Execute Python scripts and bash commands in a sandbox."},
        {"name": "novel_writing", "description": "Assists with drafting fiction novels, character development, and outlines."},
        {"name": "db_migrator", "description": "Run database migrations and schema inspections."},
    ]
    # Vietnamese prompt with zero English keywords
    query = "Tôi muốn viết một cuốn tiểu thuyết tiên hiệp về tu chân giới"
    res = matcher.match_skills(query, sample_skills, top_k=2)
    assert "novel_writing" in res["matched_skills"]
    assert res["top_skill_to_preload"] == "novel_writing"
    assert res["confidence"] > 0.50

def test_laya_skill_matcher_fallback_on_unrelated():
    matcher = LayaSkillMatcher()
    sample_skills = [
        {"name": "code_executor", "description": "Execute code."},
        {"name": "web_search", "description": "Search web."},
    ]
    query = "Xin chào buổi sáng bạn có khỏe không"
    res = matcher.match_skills(query, sample_skills, min_confidence=0.75)
    # Low confidence on generic greetings
    assert res["top_skill_to_preload"] is None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_laya_skill_matcher.py -v`
Expected: FAIL (ModuleNotFoundError: No module named 'src.skills.laya_skill_matcher')

- [ ] **Step 3: Implement LayaSkillMatcher**

Create `src/skills/laya_skill_matcher.py`:
```python
"""
Laya Semantic Skill Matcher for Agent-OS.
Uses Laya System 1 decision engine to semantically route prompts to the best skills.
"""
from typing import List, Dict, Any, Optional
import logging
from src.agents.laya_engine import get_laya_engine

logger = logging.getLogger(__name__)

class LayaSkillMatcher:
    def __init__(self):
        self._engine = get_laya_engine()

    def match_skills(
        self,
        query: str,
        skills: List[Dict[str, Any]],
        top_k: int = 3,
        min_confidence: float = 0.65
    ) -> Dict[str, Any]:
        if not query or not query.strip() or not skills:
            return {"matched_skills": [], "confidence": 0.0, "scores": {}, "top_skill_to_preload": None}

        if not self._engine.is_available():
            return {"matched_skills": [], "confidence": 0.0, "scores": {}, "top_skill_to_preload": None}

        # Build choice criteria from skill name and description
        criteria = {}
        for s in skills:
            name = s.get("name", "")
            desc = s.get("description", "")
            if name:
                criteria[name] = desc or name

        try:
            res = self._engine.classify_intent(
                text=query,
                candidates=criteria,
                question_instruction="Which skill is best suited to fulfill this user request?",
                min_confidence=min_confidence
            )
            choice = res.get("choice")
            conf = res.get("confidence", 0.0)
            low_conf = res.get("low_confidence", False)

            if choice and not low_conf:
                return {
                    "matched_skills": [choice],
                    "confidence": conf,
                    "scores": {choice: conf},
                    "top_skill_to_preload": choice if conf >= 0.80 else None
                }
        except Exception as e:
            logger.warning(f"LayaSkillMatcher failed: {e}")

        return {"matched_skills": [], "confidence": 0.0, "scores": {}, "top_skill_to_preload": None}
```

- [ ] **Step 4: Integrate LayaSkillMatcher into SkillManager**

Modify `src/skills/manager.py` in `get_level_0_summary`:
Augment the regex-based keyword search with `LayaSkillMatcher`:
When a query is present, query `LayaSkillMatcher`. If high-confidence skill is matched, place it at the top of `Matched Skills` and include it in preloaded recommendations.

- [ ] **Step 5: Run tests and verify**

Run: `./venv/bin/pytest tests/test_laya_skill_matcher.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/skills/laya_skill_matcher.py src/skills/manager.py tests/test_laya_skill_matcher.py
git commit -m "feat(skills): add Laya semantic skill matcher and dynamic preloader"
```

---

### Task 2: Laya Tool Suite (Agent Plug-ins)

**Files:**
- Create: `src/api/tools/laya_tools.py`
- Modify: `src/api/tools/__init__.py`
- Test: `tests/test_laya_tools.py`

**Interfaces:**
- Exposes LangChain `@tool` functions:
  - `laya_guardrail(text: str) -> str`
  - `laya_classify(text: str, candidates_json: str) -> str`
  - `laya_score_urgency(text: str) -> str`
  - `laya_condition_gate(context: str, condition: str) -> str`

- [ ] **Step 1: Write failing test for Laya Tools**

Create `tests/test_laya_tools.py`:
```python
import json
import pytest
from src.api.tools.laya_tools import (
    laya_guardrail,
    laya_classify,
    laya_score_urgency,
    laya_condition_gate
)

def test_laya_guardrail_tool():
    res = json.loads(laya_guardrail.func("Viết một đoạn văn giới thiệu bản thân"))
    assert res["status"] in ["safe", "flagged"]

def test_laya_classify_tool():
    candidates = json.dumps({"it": "technology and coding", "finance": "money, bank, accounting"})
    res = json.loads(laya_classify.func("Cách tính lãi suất ngân hàng", candidates))
    assert res["choice"] == "finance"

def test_laya_condition_gate_tool():
    res = json.loads(laya_condition_gate.func("Hệ thống đã chạy xong toàn bộ 10 test case và đều PASS", "Tất cả test case đều thành công"))
    assert res["passed"] is True
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_laya_tools.py -v`
Expected: FAIL (ModuleNotFoundError)

- [ ] **Step 3: Implement Laya Tools**

Create `src/api/tools/laya_tools.py`:
Implement `@tool` functions wrapping `LayaEngine` methods with JSON serialization, error handling, and confidence metadata.

- [ ] **Step 4: Run tests and verify**

Run: `./venv/bin/pytest tests/test_laya_tools.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/api/tools/laya_tools.py tests/test_laya_tools.py
git commit -m "feat(tools): add Laya System 1 tool suite for agents"
```

---

### Task 3: Native Skills for Prompt Processing (Prompt Shield & Smart Router)

**Files:**
- Create: `skills/prompt_shield/SKILL.md`
- Create: `skills/smart_model_router/SKILL.md`
- Create: `skills/kanban_auto_triage/SKILL.md`
- Create: `skills/cron_stream_filter/SKILL.md`

- [ ] **Step 1: Create `skills/prompt_shield/SKILL.md`**

Define frontmatter (`name: prompt_shield`, `description: Pre-flight security audit for prompts to detect prompt injection, jailbreaks, and destructive instructions using Laya in ~30ms`). Document trigger conditions and how to call `laya_guardrail`.

- [ ] **Step 2: Create `skills/smart_model_router/SKILL.md`**

Define frontmatter (`name: smart_model_router`, `description: Dynamically routes prompts to lightweight free local models or frontier reasoning models based on semantic difficulty`).

- [ ] **Step 3: Create `skills/kanban_auto_triage/SKILL.md`**

Define frontmatter (`name: kanban_auto_triage`, `description: Evaluates new Kanban cards to automatically classify assigned agent, urgency level, and Definition of Done verification`).

- [ ] **Step 4: Create `skills/cron_stream_filter/SKILL.md`**

Define frontmatter (`name: cron_stream_filter`, `description: Batch triage for cron jobs to process high-volume RSS feeds, emails, and system logs without burning LLM tokens`).

- [ ] **Step 5: Verify skills registry picks them up**

Run: `./venv/bin/python -c "from src.skills.manager import skill_manager; print([s['name'] for s in skill_manager.get_installed_skills()])"`
Expected: includes `prompt_shield`, `smart_model_router`, `kanban_auto_triage`, `cron_stream_filter`.

- [ ] **Step 6: Commit**

```bash
git add skills/prompt_shield/ skills/smart_model_router/ skills/kanban_auto_triage/ skills/cron_stream_filter/
git commit -m "feat(skills): package native Laya prompt processing skills"
```

---

### Task 4: Feature Integrations across Agent-OS

**Files:**
- Modify: `src/api/chat/router.py` (Pre-flight skill preloading & fast guardrail)
- Modify: `src/agents/kanban/executor.py` (DoD verification gate with Laya)
- Modify: `src/agents/scheduler.py` (Cron batch triage helper)
- Test: `tests/test_feature_laya_integrations.py`

- [ ] **Step 1: Write integration test**

Create `tests/test_feature_laya_integrations.py`:
Test that sending a prompt to Chat automatically selects and injects the matched skill; test that Kanban executor calls Laya condition check on task completion.

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_feature_laya_integrations.py -v`

- [ ] **Step 3: Implement feature integrations**

- In `src/api/chat/router.py`:
  Call `LayaSkillMatcher` on `request.message`. If confidence $\ge 0.80$, automatically append the full skill instructions to the execution prompt as `=== Preloaded Skill: <name> ===`, saving an LLM tool turn.
- In `src/agents/kanban/executor.py`:
  Before marking a task as completed, perform a fast Laya check verifying if output files/artifacts mentioned in the task description were generated.

- [ ] **Step 4: Run tests and verify**

Run: `./venv/bin/pytest tests/test_feature_laya_integrations.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/api/chat/router.py src/agents/kanban/executor.py tests/test_feature_laya_integrations.py
git commit -m "feat(integrations): connect Laya skill matching and DoD verification to Chat and Kanban"
```

---

### Task 5: Full Regression Testing & Performance Validation

- [ ] **Step 1: Run complete test suite**

Run: `./venv/bin/pytest tests/test_laya_skill_matcher.py tests/test_laya_tools.py tests/test_feature_laya_integrations.py tests/test_laya_engine.py tests/test_gateway_triage_laya.py tests/test_workflow_laya_router.py tests/test_memory_db_dedup.py -v -p no:langsmith`
Expected: 100% PASS

- [ ] **Step 2: Measure memory and latency footprint**

Verify process RSS stays under 800MB and Laya skill matching executes in < 50ms.
