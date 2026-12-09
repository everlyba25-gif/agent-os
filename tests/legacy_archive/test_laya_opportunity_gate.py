import pytest
from src.agents.laya_opportunity_gate import LayaOpportunityGate

def test_laya_opportunity_gate_relevant_task():
    gate = LayaOpportunityGate()
    candidate = {
        "source": "kanban",
        "title": "Bug: Memory leak in PDF parser worker",
        "description": "The worker crashes after processing 50 large PDF files."
    }
    profile = {
        "id": "emp_developer",
        "name": "Alex Dev",
        "role": "Backend Engineer"
    }
    res = gate.evaluate_candidate(candidate, profile)
    assert res["actionable"] is True
    assert res["confidence"] >= 0.60

def test_laya_opportunity_gate_irrelevant_task():
    gate = LayaOpportunityGate()
    candidate = {
        "source": "news",
        "title": "Celebrity gossips today in Hollywood",
        "description": "Actors attended movie premiere."
    }
    profile = {
        "id": "emp_developer",
        "name": "Alex Dev",
        "role": "Backend Engineer"
    }
    res = gate.evaluate_candidate(candidate, profile)
    assert res["actionable"] is False
