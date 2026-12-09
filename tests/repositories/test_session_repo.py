import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.session_repo import SessionRepository

def test_session_repo_lifecycle(tmp_path):
    mgr = DatabaseConnectionManager(str(tmp_path / "sessions.db"))
    repo = SessionRepository(mgr)
    repo.init_schema()

    # Create session
    repo.create_session("sess-123", title="Session One", profile_name="default")
    sess = repo.get_session("sess-123")
    assert sess is not None
    assert sess["title"] == "Session One"

    # Add message
    repo.add_message("sess-123", role="user", content="Hello world")
    repo.add_message("sess-123", role="assistant", content="Hi there!")
    msgs = repo.get_messages("sess-123")
    assert len(msgs) == 2
    assert msgs[0]["content"] == "Hello world"
    assert msgs[1]["content"] == "Hi there!"

    # Rename & Pin
    repo.rename_session("sess-123", "Renamed Session")
    repo.pin_session("sess-123", is_pinned=True)
    updated = repo.get_session("sess-123")
    assert updated["title"] == "Renamed Session"
    assert updated["is_pinned"] == 1

    # Delete
    repo.delete_session("sess-123")
    assert repo.get_session("sess-123") is None
