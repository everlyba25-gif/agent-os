import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.knowledge_repo import KnowledgeRepository

def test_knowledge_repo_notes_and_facts(tmp_path):
    mgr = DatabaseConnectionManager(str(tmp_path / "knowledge.db"))
    repo = KnowledgeRepository(mgr)
    repo.init_schema()

    note = repo.save_smart_note("note-1", title="Release Guidelines", content="Always test before release")
    assert note["id"] == "note-1"
    fetched = repo.get_smart_note("note-1")
    assert fetched["title"] == "Release Guidelines"

    repo.save_knowledge(key="system_role", value="AI Assistant Operating System", category="core")
    knowledge = repo.query_knowledge(category="core")
    assert any(k["key"] == "system_role" for k in knowledge)

    assert repo.delete_smart_note("note-1") is True
