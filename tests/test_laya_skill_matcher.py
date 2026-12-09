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


def test_laya_skill_matcher_creative_chapter_writing():
    matcher = LayaSkillMatcher()
    sample_skills = [
        {"name": "github-repo-management", "description": "Clone/create/fork repos; manage remotes, releases."},
        {"name": "terminal", "description": "Run shell commands in local terminal."},
        {"name": "web_search", "description": "Search the web."},
    ]
    query = 'viết Chương 18 — "Kho 4, cảng sông" (số từ tuỳ thuộc nội dung nhưng không dưới ~3000 từ) và lưu file'
    res = matcher.match_skills(query, sample_skills, min_confidence=0.70)
    assert res["matched_skills"] == []
    assert res["top_skill_to_preload"] is None

