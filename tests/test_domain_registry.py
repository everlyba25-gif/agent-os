from __future__ import annotations
import pytest
from src.agents.collaboration.domain_registry import DomainRegistry, DomainBlueprint, CanvasTabDefinition

def test_registry_contains_five_core_domains():
    blueprints = DomainRegistry.list_blueprints()
    domain_ids = [b.domain_id for b in blueprints]
    assert "FINANCE_ACCOUNTING" in domain_ids
    assert "HR_RECRUITMENT" in domain_ids
    assert "SALES_OUTBOUND" in domain_ids
    assert "WRITING_STUDIO" in domain_ids
    assert "SOFTWARE_ENGINEERING" in domain_ids

def test_finance_blueprint_structure():
    bp = DomainRegistry.get_blueprint("FINANCE_ACCOUNTING")
    assert bp is not None
    assert bp.display_name == "Kế Toán, Tài Chính & Đối Soát"
    assert any(t.widget_type == "spreadsheet" for t in bp.tabs)
    assert any("reconciliation" in t.artifact_key for t in bp.tabs)
    assert len(bp.prompt_chips) >= 3

def test_hr_blueprint_structure():
    bp = DomainRegistry.get_blueprint("HR_RECRUITMENT")
    assert bp is not None
    assert any(t.widget_type == "kanban" for t in bp.tabs)
    assert any(t.widget_type == "scorecard" for t in bp.tabs)

def test_sales_blueprint_structure():
    bp = DomainRegistry.get_blueprint("SALES_OUTBOUND")
    assert bp is not None
    assert any(t.widget_type == "kanban" for t in bp.tabs)
    assert any("quotation" in t.artifact_key or "deals" in t.artifact_key for t in bp.tabs)

def test_writing_blueprint_structure():
    bp = DomainRegistry.get_blueprint("WRITING_STUDIO")
    assert bp is not None
    assert any(t.widget_type == "rich_doc" for t in bp.tabs)
    assert any(t.artifact_key == "draft" or t.artifact_key == "chapter" for t in bp.tabs)

def test_software_blueprint_structure():
    bp = DomainRegistry.get_blueprint("SOFTWARE_ENGINEERING")
    assert bp is not None
    assert any(t.widget_type == "redline" or t.widget_type == "code_diff" for t in bp.tabs)
    assert any(t.artifact_key == "diff" for t in bp.tabs)
