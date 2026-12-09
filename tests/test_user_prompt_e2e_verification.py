import pytest
import os
import sys
from pathlib import Path

from src.agents.laya_config import resolve_laya_path
from src.agents.collaboration.goal_delegator import classify_and_route_crew_goal
from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager
from src.memory.db import memory_db

@pytest.mark.anyio
async def test_user_exact_prompt_e2e_flow():
    """
    Simulates the exact user request:
    "Khảo sát và đánh giá các đối thủ cạnh tranh chính trong mảng AI Agent OS, lập bảng so sánh tính năng và mô hình định giá."
    """
    user_prompt = "Khảo sát và đánh giá các đối thủ cạnh tranh chính trong mảng AI Agent OS, lập bảng so sánh tính năng và mô hình định giá."
    
    # 1. Verify in-project Laya package resolution
    laya_path = resolve_laya_path()
    assert laya_path is not None, "Laya path must be resolved"
    assert "scratch/agent-os/packages/laya" in str(laya_path), f"Laya path must be inside project packages/laya, got: {laya_path}"
    
    # 2. Verify routing selects crew_research with high confidence
    routing_result = classify_and_route_crew_goal(user_prompt)
    assert routing_result["crew_id"] == "crew_research", f"Expected crew_research, got: {routing_result['crew_id']}"
    assert routing_result["confidence"] >= 0.70, f"Expected confidence >= 0.70, got: {routing_result['confidence']}"
    assert routing_result["is_ambiguous"] is False, "Should be confident, not ambiguous"

    # 3. Verify dynamic AI decomposition selects ONLY research squad members
    cos = ChiefOfStaffOrchestrator(crew_id="crew_research")
    research_templates = [
        {"id": "emp_researcher", "name": "Researcher", "role": "Lead Market & Tech Researcher"},
        {"id": "emp_lead_pm", "name": "Lead PM", "role": "Product & Pricing Strategist"},
        {"id": "emp_seo_analyst", "name": "SEO Analyst", "role": "Competitive Intelligence Analyst"}
    ]
    tasks = cos.decompose_goal(
        goal=user_prompt,
        available_templates=research_templates,
        goal_id="goal_user_prompt_simulation_001",
        domain_type="RESEARCH"
    )
    
    assert len(tasks) >= 3, f"Expected at least 3 tasks, got: {len(tasks)}"
    
    research_bot_ids = {"emp_researcher", "emp_lead_pm", "emp_seo_analyst", "researcher", "lead_pm", "seo_analyst"}
    engineering_bot_ids = {"senior_developer", "qa_security_reviewer", "technical_writer", "emp_senior_developer"}
    
    for task in tasks:
        # Check assigned agent is from research squad
        assigned = (task.get("assigned_template_id") or task.get("assigned_agent", "")).replace("@", "")
        assert assigned in research_bot_ids, f"Task '{task['title']}' assigned to non-research bot: {assigned}"
        assert assigned not in engineering_bot_ids, f"Task '{task['title']}' illegally assigned to engineering bot: {assigned}"
        
        # Verify deliverable artifact is research-domain, not engineering code diffs
        art_path = task.get("output_artifact_path", "")
        assert "diff.patch" not in art_path, "Research task must not output code diff.patch"
        assert "qa_audit.md" not in art_path, "Research task must not output qa_audit.md"
        assert any(k in art_path for k in ["survey", "pricing", "matrix", "feasibility", "summary", "report", "analysis", "market", "overview"]), (
            f"Artifact path {art_path} does not reflect research domain"
        )

    # 4. Verify Goal Workspace isolation prevents leaking old shared files
    gw_manager = GoalWorkspaceManager()
    goal_id = "goal_user_prompt_simulation_001"
    
    # Intentionally plant a dummy legacy file in crew_research/shared/
    shared_dir = Path("workspaces/crew_research/shared")
    shared_dir.mkdir(parents=True, exist_ok=True)
    leaked_canary = shared_dir / "old_2024_leaked_file.md"
    leaked_canary.write_text("old leaked data", encoding="utf-8")
    
    # Query deliverables for the brand new goal
    artifacts = gw_manager.list_goal_artifacts("crew_research", goal_id=goal_id)
    artifact_names = [a["name"] for a in artifacts]
    
    # Must be strictly empty (0 files) and must NOT contain old_2024_leaked_file.md
    assert len(artifacts) == 0, f"Initial deliverables must be 0, but found: {artifacts}"
    assert "old_2024_leaked_file.md" not in artifact_names, "Leaked file from shared/ was returned!"

@pytest.mark.anyio
async def test_edge_cases_and_resilience():
    """
    Tests edge cases:
    - Empty prompt
    - Completely unknown gibberish prompt (low confidence rejection)
    - Future dynamic crew without any hardcoded rule
    - Crew with zero members (safe fallback without crashing)
    """
    # 1. Empty prompt
    res_empty = classify_and_route_crew_goal("")
    assert res_empty["confidence"] == 0.0
    assert res_empty["is_ambiguous"] is True
    
    # 2. Gibberish prompt
    res_gibberish = classify_and_route_crew_goal("asdkjhasd qwieuoiquw zxmcnbzxcn")
    assert res_gibberish["is_ambiguous"] is True
    assert res_gibberish["confidence"] < 0.35
    
    # 3. Dynamic Future Crew: e.g. crew_biomedical
    try:
        memory_db.crew_repo.create_crew(
            crew_id="crew_biomedical",
            name="Biomedical Research Crew",
            chief_of_staff_id="emp_bio_cos",
            description="Chuyên nghiên cứu gen, phân tích cấu trúc protein, AlphaFold và dữ liệu sinh học phân tử lâm sàng",
            domain_type="BIOMEDICAL"
        )
        
        bio_prompt = "Phân tích cấu trúc protein và tìm kiếm đột biến gen liên quan đến ung thư biểu mô."
        bio_route = classify_and_route_crew_goal(bio_prompt)
        assert bio_route["crew_id"] == "crew_biomedical", f"Expected crew_biomedical, got {bio_route['crew_id']}"
    finally:
        # Cleanup
        try:
            with memory_db.connect() as conn:
                conn.execute("DELETE FROM crews WHERE id = ?", ("crew_biomedical",))
                conn.commit()
        except Exception:
            pass

    # 4. Crew with 0 members: decompose_goal must not crash
    cos = ChiefOfStaffOrchestrator(crew_id="crew_nonexistent_empty")
    decomp_fallback = cos.decompose_goal(
        goal="Thực hiện tác vụ bất kỳ",
        available_templates=[]
    )
    assert decomp_fallback is not None
    assert len(decomp_fallback) > 0
    for t in decomp_fallback:
        assert t["assigned_template_id"] == "general_specialist"
