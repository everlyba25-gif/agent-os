import pytest
from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator

SAMPLE_TEMPLATES = [
    {
        "id": "senior_developer",
        "name": "Senior Developer",
        "responsibilities": ["Write backend code", "Implement API endpoints", "Unit tests"],
        "non_goals": ["Do not conduct financial auditing", "Do not design Figma graphics"]
    },
    {
        "id": "qa_security_reviewer",
        "name": "QA Reviewer",
        "responsibilities": ["Security testing", "Code audit", "Regression test suite"],
        "non_goals": ["Do not write feature implementation code", "Do not merge code"]
    },
    {
        "id": "figma_bro",
        "name": "Figma Bro",
        "responsibilities": ["UI design", "CSS tokens", "Component layout"],
        "non_goals": ["Do not deploy backend code"]
    }
]

def test_chief_of_staff_role_matching():
    cos = ChiefOfStaffOrchestrator(crew_id="crew_1")
    
    # Coding task matches senior_developer
    bot_dev = cos.match_bot_for_task(
        "Implement OAuth endpoints in FastAPI",
        "Write auth controller and token verification",
        SAMPLE_TEMPLATES
    )
    assert bot_dev == "senior_developer"

    # QA task matches qa_security_reviewer
    bot_qa = cos.match_bot_for_task(
        "Audit CSRF vulnerabilities",
        "Run security penetration and test suite against OAuth",
        SAMPLE_TEMPLATES
    )
    assert bot_qa == "qa_security_reviewer"

    # Design task matches figma_bro
    bot_ui = cos.match_bot_for_task(
        "Create Dark Mode UI button component",
        "Extract CSS design tokens and layout",
        SAMPLE_TEMPLATES
    )
    assert bot_ui == "figma_bro"

def test_chief_of_staff_strict_non_goal_enforcement():
    cos = ChiefOfStaffOrchestrator(crew_id="crew_1")
    # Even if someone mentions test + code, feature coding cannot go to QA Reviewer due to non_goals
    matched = cos.match_bot_for_task(
        "Write implementation code for database models",
        "Write python code for user table",
        SAMPLE_TEMPLATES
    )
    assert matched != "qa_security_reviewer"
    assert matched == "senior_developer"

def test_chief_of_staff_goal_decomposition():
    cos = ChiefOfStaffOrchestrator(crew_id="crew_1")
    tasks = cos.decompose_goal("OAuth Rate Limiter", SAMPLE_TEMPLATES)
    assert len(tasks) == 3
    assert tasks[0]["assigned_template_id"] == "senior_developer"
    assert tasks[1]["assigned_template_id"] == "senior_developer"
    assert tasks[2]["assigned_template_id"] == "qa_security_reviewer"
    assert tasks[2]["node_type"] == "AUDITOR"
