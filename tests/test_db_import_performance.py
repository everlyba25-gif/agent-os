import subprocess
import sys


def test_import_db_module_under_threshold():
    """Verify that importing src.memory.db in a clean python process takes less than 0.6s."""
    cmd = [
        sys.executable,
        "-c",
        "import time; t0 = time.time(); import src.memory.db; print(f'{time.time() - t0:.4f}')"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    duration = float(result.stdout.strip())
    assert duration < 0.6, f"Importing src.memory.db took too long: {duration}s"


def test_memory_db_clean_teardown(tmp_path):
    """Verify that MemoryDB can be cleanly created and closed without hanging."""
    import src.memory.db as db_module
    db = db_module.MemoryDB()
    # Execute a simple query
    with db.connection_scope() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        assert cursor.fetchone()[0] == 1
    db.close()
    assert db._pool is None or db._pool.active_count == 0
