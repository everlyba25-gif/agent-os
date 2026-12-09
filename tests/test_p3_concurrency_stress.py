import threading
import time
from src.database.connection import DatabaseConnectionManager
from src.memory.db import MemoryDB


def test_sqlite_pool_high_concurrency_stress(tmp_path):
    db_file = str(tmp_path / "stress.db")
    mdb = MemoryDB(db_path=db_file)
    mdb.conn_mgr = DatabaseConnectionManager(db_path=db_file, max_connections=8)

    errors = []
    num_threads = 24
    ops_per_thread = 20

    def worker(tid: int):
        try:
            for i in range(ops_per_thread):
                mdb.add_metric(token_count=tid * 100 + i, request_count=1, api_latency=0.05)
                if i % 5 == 0:
                    mdb.get_metrics(limit=5)
        except Exception as exc:
            errors.append((tid, exc))

    threads = [threading.Thread(target=worker, args=(t,)) for t in range(num_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert errors == [], f"Concurrency errors occurred: {errors}"
    with mdb.get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM system_metrics").fetchone()[0]
        assert count == num_threads * ops_per_thread
    assert mdb.conn_mgr._pool.active_count == 0
    mdb.close()


def test_sqlite_pool_exhaustion_waits_and_recovers(tmp_path):
    db_file = str(tmp_path / "exhaust.db")
    mgr = DatabaseConnectionManager(db_path=db_file, max_connections=2)

    c1 = mgr.get_connection()
    c2 = mgr.get_connection()
    assert mgr._pool.active_count == 2

    acquired = []

    def delayed_acquire():
        with mgr.get_connection() as c3:
            acquired.append(c3.execute("SELECT 42").fetchone()[0])

    t = threading.Thread(target=delayed_acquire)
    t.start()
    time.sleep(0.15)
    c1.close()
    t.join(timeout=5.0)

    c2.close()
    assert acquired == [42]
    assert mgr._pool.active_count == 0
    mgr.close()
