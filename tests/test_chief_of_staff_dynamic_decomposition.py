import pytest
from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator

@pytest.mark.anyio
async def test_dynamic_ai_decomposition_for_research_desk():
    """Kiểm tra Chief of Staff phân rã mục tiêu Research thành các tasks nghiên cứu và gán đúng @researcher, @lead_pm."""
    cos = ChiefOfStaffOrchestrator(crew_id="crew_research")
    templates = [
        {"id": "emp_researcher", "name": "Researcher", "role": "Lead Market & Tech Researcher"},
        {"id": "emp_lead_pm", "name": "Lead PM", "role": "Product & Pricing Strategist"},
        {"id": "emp_seo_analyst", "name": "SEO Analyst", "role": "Competitive Intelligence Analyst"}
    ]
    prompt = "Khảo sát và đánh giá các đối thủ cạnh tranh chính trong mảng AI Agent OS, lập bảng so sánh tính năng và mô hình định giá."

    tasks = cos.decompose_goal(
        goal=prompt,
        available_templates=templates,
        goal_id="goal_test_res_01",
        domain_type="RESEARCH"
    )

    assert len(tasks) >= 3
    # Phải gán cho thành viên thực tế của Research squad, KHÔNG được gán cho senior_developer
    assigned_bots = [t["assigned_template_id"] for t in tasks]
    for b in assigned_bots:
        assert b in ["emp_researcher", "emp_lead_pm", "emp_seo_analyst", "researcher", "lead_pm", "seo_analyst"], f"Invalid bot: {b}"
    assert "senior_developer" not in assigned_bots

    # Artifacts phải là tài liệu nghiên cứu / báo cáo, KHÔNG được là diff.patch hay qa_audit.md
    output_artifacts = [t.get("output_artifact_path", "") for t in tasks]
    assert not any("diff.patch" in a for a in output_artifacts), "Research tasks should not produce diff.patch"
    assert not any("qa_audit.md" in a for a in output_artifacts), "Research tasks should not produce qa_audit.md"
    assert any("survey" in a.lower() or "matrix" in a.lower() or "market" in a.lower() or "pricing" in a.lower() or "analysis" in a.lower() or "report" in a.lower() or "research" in a.lower() for a in output_artifacts)
