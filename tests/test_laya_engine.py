import pytest
from concurrent.futures import ThreadPoolExecutor
from src.agents.laya_engine import get_laya_engine

def test_laya_engine_singleton():
    engine1 = get_laya_engine()
    engine2 = get_laya_engine()
    assert engine1 is engine2

def test_laya_classify_intent():
    engine = get_laya_engine()
    candidates = {
        "emp_developer": "writing code, fixing bugs, programming, terminal commands",
        "emp_researcher": "researching topics, finding information, documentation analysis",
    }
    result = engine.classify_intent("Fix the memory leak in auth server", candidates)
    assert "choice" in result
    assert result["choice"] == "emp_developer"
    assert result["confidence"] > 0.0
    assert "low_confidence" in result

def test_laya_evaluate_condition():
    engine = get_laya_engine()
    condition = "Check if unit tests passed"
    context = "All 25 tests passed successfully with 100% coverage."
    result = engine.evaluate_condition(context, condition)
    assert "decision" in result
    assert result["decision"] in ["YES", "NO"]
    assert "confidence" in result
    assert "low_confidence" in result

def test_laya_fail_closed_on_empty():
    engine = get_laya_engine()
    result = engine.evaluate_condition("", "")
    assert "decision" in result
    # Fail-Closed security verification: empty input must default to NO
    assert result["decision"] == "NO"
    assert result["low_confidence"] is True

def test_laya_score_urgency():
    engine = get_laya_engine()
    result = engine.score_urgency("System is totally down in production emergency")
    assert "urgency" in result
    assert result["urgency"] in ["low", "medium", "urgent", "critical"]

def test_laya_warmup():
    engine = get_laya_engine()
    assert engine.warmup() is True

def test_laya_concurrency_thread_safety():
    engine = get_laya_engine()
    candidates = {
        "emp_developer": "programming, bug fixes, terminal, backend code",
        "emp_researcher": "web research, academic papers, documentation",
        "emp_lead_pm": "project roadmap, planning sprints, decomposing tasks",
    }
    tasks = [
        ("Deploy the new hotfix for payment gateway crash", "emp_developer"),
        ("Conduct literature review on transformer attention architectures", "emp_researcher"),
        ("Sprint breakdown and milestone planning for Q3 release", "emp_lead_pm"),
        ("Refactor SQLAlchemy models to resolve circular dependency", "emp_developer"),
        ("Analyze competitor benchmarking documentation", "emp_researcher"),
    ]

    def run_classify(item):
        text, expected = item
        res = engine.classify_intent(text, candidates)
        return res["choice"], expected

    with ThreadPoolExecutor(max_workers=5) as executor:
        results = list(executor.map(run_classify, tasks))

    for choice, expected in results:
        assert choice == expected
