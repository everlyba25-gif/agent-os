import asyncio
import logging
from typing import Optional
from sqlalchemy.exc import ProgrammingError

from poledoc.session import SessionLocal
from poledoc.models import IngestionTask
from poledoc.services.agent_orchestrator import orchestrator

logger = logging.getLogger("poledoc.task_queue")

POLL_INTERVAL = 2.0


class TaskQueue:
    def __init__(self):
        self._worker_task: Optional[asyncio.Task] = None
        self._running = False
        self._table_warned = False

    async def enqueue(self, project_id: int, document_id: int) -> int:
        db = SessionLocal()
        try:
            task = IngestionTask(
                project_id=project_id,
                document_id=document_id,
                status="pending",
            )
            db.add(task)
            db.commit()
            db.refresh(task)
            logger.info(f"Enqueued ingestion task {task.id} for document {document_id}")
            return task.id
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to enqueue task: {e}")
            raise
        finally:
            db.close()

    async def _process_task(self, task_id: int) -> None:
        db = SessionLocal()
        try:
            task = db.query(IngestionTask).filter(IngestionTask.id == task_id).first()
            if not task:
                logger.error(f"Task {task_id} not found in database.")
                return
            task.status = "processing"
            db.commit()
            logger.info(f"Processing task {task.id} for document {task.document_id}...")
            await orchestrator.process_document(task.document_id, db)
            task.status = "completed"
            db.commit()
            logger.info(f"Task {task.id} completed for document {task.document_id}")
        except Exception as e:
            db.rollback()
            task = db.query(IngestionTask).filter(IngestionTask.id == task_id).first()
            if task:
                task.retry_count = (task.retry_count or 0) + 1
                if task.retry_count < task.max_retries:
                    task.status = "pending"
                    logger.warning(f"Task {task.id} failed (attempt {task.retry_count}/{task.max_retries}): {e}. Requeueing.")
                else:
                    task.status = "failed"
                    task.error_message = str(e)
                    logger.error(f"Task {task.id} failed after {task.retry_count} attempts: {e}")
                db.commit()
        finally:
            db.close()

    async def _worker_loop(self) -> None:
        logger.info("Task queue worker started.")
        while self._running:
            try:
                db = SessionLocal()
                try:
                    pending = (
                        db.query(IngestionTask)
                        .filter(IngestionTask.status == "pending")
                        .order_by(IngestionTask.created_at)
                        .limit(1)
                        .all()
                    )
                finally:
                    db.close()

                if pending:
                    await self._process_task(pending[0].id)
                else:
                    await asyncio.sleep(POLL_INTERVAL)
            except ProgrammingError as e:
                if "does not exist" in str(e) and not self._table_warned:
                    self._table_warned = True
                    logger.warning(
                        "Ingestion DB tables not found — task queue worker stopped. "
                        "Create tables first (client.ensure_tables() or alembic)."
                    )
                self._running = False
            except Exception as e:
                logger.error(f"Worker loop error: {e}")
                await asyncio.sleep(POLL_INTERVAL)

    def start(self) -> None:
        if self._running:
            logger.warning("Task queue worker already running.")
            return
        self._running = True
        self._worker_task = asyncio.create_task(self._worker_loop())
        logger.info("Task queue worker scheduled.")

    async def stop(self) -> None:
        self._running = False
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
            self._worker_task = None
        logger.info("Task queue worker stopped.")


task_queue = TaskQueue()
