import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.space_repo import SpaceRepository

def test_space_repo_crud_and_locks(tmp_path):
    mgr = DatabaseConnectionManager(str(tmp_path / "spaces.db"))
    repo = SpaceRepository(mgr)
    repo.init_schema()

    space = repo.create_space("spc-1", "Product Docs", "Documentation space")
    assert space["id"] == "spc-1"

    page = repo.create_page("pg-1", "spc-1", "Architecture", "# Overview\nContent here")
    assert page["id"] == "pg-1"
    assert page["space_id"] == "spc-1"

    # Revision (create_page already creates revision 1)
    repo.save_revision("pg-1", 2, "# Overview\nUpdated content", author="user")
    revs = repo.get_revisions("pg-1")
    assert len(revs) == 2

    # Concurrent editing lock
    locked = repo.acquire_lock("pg-1", user_id="user-1", lease_seconds=60)
    assert locked is True
    assert repo.release_lock("pg-1", user_id="user-1") is True
