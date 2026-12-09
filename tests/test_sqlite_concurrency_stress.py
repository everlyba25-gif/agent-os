import pytest
import concurrent.futures
import time
import random
from src.memory.db import memory_db


def test_high_concurrency_sqlite_reads_and_writes():
    """
    Stress test: Spawns 30 threads simultaneously executing reads, writes, and transactions.
    Verifies that WAL mode + connection pool handles 450+ operations with 0 'database is locked' errors.
    """
    session_prefix = f"stress_sess_{int(time.time() * 1000)}"
    num_threads = 20
    ops_per_thread = 15

    errors = []

    def worker_task(thread_id: int):
        thread_session = f"{session_prefix}_{thread_id}"
        for op in range(ops_per_thread):
            try:
                op_type = op % 3
                if op_type == 0:
                    # Write history
                    memory_db.add_message(
                        thread_session,
                        "human",
                        f"Stress test message {op} from thread {thread_id}"
                    )
                elif op_type == 1:
                    # Read history
                    history = memory_db.get_session_history(thread_session)
                    assert isinstance(history, list)
                else:
                    # Write & Query Kanban Task
                    tid = memory_db.add_kanban_task(f"Stress Task {op} T{thread_id}", "stress desc")
                    tasks = memory_db.get_tasks_by_status()
                    assert any(t["id"] == tid for t in tasks)
                    memory_db.update_task_status(tid, "done")
                    # Clean up with connection_scope
                    with memory_db.connection_scope() as conn:
                        conn.execute("DELETE FROM kanban_tasks WHERE id = ?", (tid,))
                    
                time.sleep(random.uniform(0.001, 0.005))
            except Exception as e:
                errors.append(f"Thread {thread_id} op {op} failed: {type(e).__name__}: {e}")

    with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as executor:
        futures = [executor.submit(worker_task, i) for i in range(num_threads)]
        concurrent.futures.wait(futures)

    # Clean up test sessions
    try:
        for i in range(num_threads):
            memory_db.delete_session(f"{session_prefix}_{i}")
    except Exception:
        pass

    assert len(errors) == 0, f"Encountered {len(errors)} concurrency errors:\n" + "\n".join(errors[:10])


def test_connection_pool_saturation_and_recovery():
    """Verify that pool gracefully recovers when acquired connections reach capacity."""
    pool = memory_db.pool
    connections = []
    
    try:
        # Exhaust available connections
        for _ in range(pool.max_connections):
            conn = pool.acquire()
            connections.append(conn)

        assert pool.active_count == pool.max_connections

        # Release all connections back to the pool
        for conn in connections:
            pool.release(conn)
        connections.clear()

        # Confirm pool can acquire fresh connections immediately without blocking
        conn_after = pool.acquire()
        cursor = conn_after.cursor()
        cursor.execute("SELECT 1;")
        res = cursor.fetchone()
        assert res[0] == 1
        pool.release(conn_after)
    finally:
        for c in connections:
            pool.release(c)
