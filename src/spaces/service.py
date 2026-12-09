"""
src/spaces/service.py - Business logic for Living Spaces, Pages, Optimistic Locking, and Human Reviews.
"""

import uuid
import logging
import asyncio
from datetime import datetime
from typing import Optional, List, Dict, Any
from src.memory.db import memory_db

logger = logging.getLogger("agentos.spaces")


class RevisionConflictError(Exception):
    """Raised when an update operation has an expected_revision that does not match current page revision."""
    def __init__(self, page_id: str, expected_revision: int, current_revision: int):
        self.page_id = page_id
        self.expected_revision = expected_revision
        self.current_revision = current_revision
        super().__init__(
            f"Conflict on page '{page_id}': expected revision {expected_revision}, "
            f"but current revision is {current_revision}. Re-read the page before modifying."
        )


class SpaceNotFoundError(Exception):
    """Raised when a requested Space does not exist."""
    pass


class PageNotFoundError(Exception):
    """Raised when a requested Page does not exist."""
    pass


class ReviewNotFoundError(Exception):
    """Raised when a requested Review does not exist."""
    pass


class SpacesService:
    def __init__(self, db=None):
        self.db = db or memory_db

    # ─── Spaces Operations ────────────────────────────────────────────────────────

    def _trigger_background_index(self, page_id: str, space_id: str):
        try:
            from src.spaces.indexer import space_indexer
            try:
                loop = asyncio.get_running_loop()
                if loop.is_running():
                    loop.create_task(space_indexer.index_page(page_id, space_id))
            except RuntimeError:
                pass
        except Exception as e:
            logger.debug(f"Failed to trigger background indexing for page '{page_id}': {e}")

    def _trigger_background_delete_index(self, page_id: str):
        try:
            from src.spaces.indexer import space_indexer
            try:
                loop = asyncio.get_running_loop()
                if loop.is_running():
                    loop.create_task(space_indexer.delete_page_index(page_id))
            except RuntimeError:
                pass
        except Exception as e:
            logger.debug(f"Failed to trigger delete index for page '{page_id}': {e}")

    def _trigger_disk_write(self, page_id: str):
        try:
            from src.spaces.disk_sync import disk_syncer
            disk_syncer.on_page_updated(page_id)
        except Exception as e:
            logger.debug(f"Failed to trigger disk write for page '{page_id}': {e}")

    def _trigger_disk_delete(self, page_id: str):
        try:
            from src.spaces.disk_sync import disk_syncer
            disk_syncer.on_page_deleted(page_id)
        except Exception as e:
            logger.debug(f"Failed to trigger disk delete for page '{page_id}': {e}")

    def list_spaces(self) -> List[Dict[str, Any]]:
        return self.db.get_spaces()

    def get_space(self, space_id: str) -> Dict[str, Any]:
        space = self.db.get_space(space_id)
        if not space:
            raise SpaceNotFoundError(f"Space '{space_id}' not found.")
        return space

    def create_space(
        self,
        name: str,
        description: str = "",
        icon: str = "folder",
        color: str = "#0969da",
        space_id: Optional[str] = None,
        mount_path: Optional[str] = None,
        sync_mode: str = "db_master"
    ) -> Dict[str, Any]:
        sid = space_id or f"space_{uuid.uuid4().hex[:10]}"
        self.db.create_space(sid, name, description, icon, color, mount_path=mount_path, sync_mode=sync_mode)
        if mount_path and sync_mode != "db_master":
            from src.spaces.disk_sync import space_file_watcher
            space_file_watcher.start_watching(sid, mount_path)
        return self.get_space(sid)

    def delete_space(self, space_id: str) -> bool:
        from src.spaces.disk_sync import space_file_watcher
        space_file_watcher.stop_watching(space_id)
        return self.db.delete_space(space_id)

    def mount_space(self, space_id: str, mount_path: str, sync_mode: str = "bidirectional") -> Dict[str, Any]:
        self.get_space(space_id)
        import os
        if not os.path.isdir(mount_path):
            os.makedirs(mount_path, exist_ok=True)

        updated_space = self.db.update_space(
            space_id,
            mount_path=mount_path,
            sync_mode=sync_mode,
            last_synced_at=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        )

        from src.spaces.disk_sync import disk_syncer, space_file_watcher
        pages = self.list_pages(space_id)
        for p in pages:
            disk_syncer.write_page_to_disk(p, updated_space)

        if sync_mode != "db_master":
            space_file_watcher.start_watching(space_id, mount_path)

        return updated_space

    def unmount_space(self, space_id: str) -> Dict[str, Any]:
        from src.spaces.disk_sync import space_file_watcher
        space_file_watcher.stop_watching(space_id)
        return self.db.update_space(space_id, mount_path=None, sync_mode="db_master")

    # ─── Pages Operations ─────────────────────────────────────────────────────────

    def list_pages(self, space_id: str) -> List[Dict[str, Any]]:
        self.get_space(space_id)  # Validate space exists
        return self.db.get_space_pages(space_id)

    def get_page(self, page_id: str) -> Dict[str, Any]:
        page = self.db.get_space_page(page_id)
        if not page:
            raise PageNotFoundError(f"Page '{page_id}' not found.")
        return page

    def create_page(
        self,
        space_id: str,
        title: str,
        content: str,
        parent_id: Optional[str] = None,
        author: str = "user",
        page_id: Optional[str] = None
    ) -> Dict[str, Any]:
        self.get_space(space_id)  # Validate space exists
        pid = page_id or f"page_{uuid.uuid4().hex[:12]}"
        created = self.db.create_space_page(pid, space_id, title, content, parent_id, author)
        self._trigger_background_index(pid, space_id)
        self._trigger_disk_write(pid)
        return created

    def update_page(
        self,
        page_id: str,
        title: str,
        content: str,
        expected_revision: Optional[int] = None,
        author: str = "user"
    ) -> Dict[str, Any]:
        current = self.get_page(page_id)
        curr_rev = current["revision"]
        if expected_revision is not None and curr_rev != expected_revision:
            raise RevisionConflictError(page_id, expected_revision, curr_rev)

        updated = self.db.update_space_page(
            page_id=page_id,
            title=title,
            content=content,
            updated_by=author,
            new_revision=curr_rev + 1
        )
        if not updated:
            raise PageNotFoundError(f"Failed to update page '{page_id}'.")
        self._trigger_background_index(page_id, updated["space_id"])
        self._trigger_disk_write(page_id)
        return updated

    def delete_page(self, page_id: str) -> bool:
        self._trigger_disk_delete(page_id)
        self._trigger_background_delete_index(page_id)
        return self.db.delete_space_page(page_id)

    def get_page_revisions(self, page_id: str) -> List[Dict[str, Any]]:
        self.get_page(page_id)
        return self.db.get_page_revisions(page_id)

    # ─── Human-in-the-Loop Reviews ───────────────────────────────────────────────

    def create_review_draft(
        self,
        space_id: str,
        title: str,
        content: str,
        page_id: Optional[str] = None,
        notes: str = "",
        author: str = "ai_agent",
        review_id: Optional[str] = None
    ) -> Dict[str, Any]:
        # Validate space exists (fallback to default space if missing)
        try:
            self.get_space(space_id)
        except SpaceNotFoundError:
            # Check if space_default exists, else create it
            try:
                self.get_space("space_default")
                space_id = "space_default"
            except SpaceNotFoundError:
                self.create_space("Chung / General", "Không gian tài liệu mặc định", space_id="space_default")
                space_id = "space_default"

        rid = review_id or f"rev_{uuid.uuid4().hex[:12]}"
        return self.db.create_page_review(rid, space_id, title, content, page_id, notes, author)

    def get_review(self, review_id: str) -> Dict[str, Any]:
        review = self.db.get_page_review(review_id)
        if not review:
            raise ReviewNotFoundError(f"Review '{review_id}' not found.")
        return review

    def list_reviews(self, space_id: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        return self.db.list_page_reviews(space_id, status)

    def approve_review(
        self,
        review_id: str,
        final_title: Optional[str] = None,
        final_content: Optional[str] = None,
        reviewer: str = "user"
    ) -> Dict[str, Any]:
        review = self.get_review(review_id)
        title = final_title or review["title"]
        content = final_content or review["content"]
        space_id = review["space_id"]
        target_page_id = review.get("page_id")

        if target_page_id:
            # Editing an existing page
            try:
                target_page = self.get_page(target_page_id)
                page = self.db.update_space_page(
                    page_id=target_page_id,
                    title=title,
                    content=content,
                    updated_by=reviewer,
                    new_revision=target_page["revision"] + 1
                )
                self._trigger_background_index(target_page_id, space_id)
                self._trigger_disk_write(target_page_id)
            except PageNotFoundError:
                # If page was deleted in the meantime, create as new
                page = self.create_page(space_id, title, content, author=reviewer)
        else:
            # Creating a brand new page
            page = self.create_page(space_id, title, content, author=reviewer)

        # Mark review as approved
        updated_rev = self.db.update_page_review_status(review_id, "approved")
        return {
            "status": "approved",
            "page": page,
            "review": updated_rev
        }

    def decline_review(self, review_id: str, reason: str = "") -> Dict[str, Any]:
        self.get_review(review_id)
        updated_rev = self.db.update_page_review_status(review_id, "declined", rejection_reason=reason)
        return {
            "status": "declined",
            "review": updated_rev
        }

    async def create_review(
        self,
        space_id: str,
        page_id: str,
        proposed_content: str,
        summary: str = "",
        author: str = "ai_agent"
    ) -> Dict[str, Any]:
        title = ""
        try:
            page = self.get_page(page_id)
            title = page.get("title", "")
        except Exception:
            title = f"Page {page_id}"
        return self.create_review_draft(
            space_id=space_id,
            title=title,
            content=proposed_content,
            page_id=page_id,
            notes=summary,
            author=author
        )

    async def search_space(self, space_id: str, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        from src.spaces.indexer import space_indexer
        return await space_indexer.search_space_knowledge(query=query, space_id=space_id, top_k=top_k)


spaces_service = SpacesService()
