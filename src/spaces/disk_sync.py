"""
src/spaces/disk_sync.py - Disk Mirroring and Watchdog Sync for Living Spaces (Pillar 2)
Supports bidirectional sync between SQLite/PostgreSQL space_pages and local Markdown files.
"""

import os
import re
import yaml
import time
import hashlib
import logging
import unicodedata
from typing import Optional, Dict, Any, List
from datetime import datetime

logger = logging.getLogger("agentos.spaces.disk_sync")


def slugify_vietnamese(text: str) -> str:
    """Converts a string (including Vietnamese with diacritics) to a safe filename slug."""
    if not text:
        return "untitled"
    # Normalize unicode to decompose accents
    nfkd = unicodedata.normalize('NFKD', text)
    # Convert 'đ' / 'Đ'
    nfkd = nfkd.replace('đ', 'd').replace('Đ', 'D')
    ascii_text = nfkd.encode('ASCII', 'ignore').decode('utf-8')
    # Lowercase, replace non-alphanumeric with hyphen
    slug = re.sub(r'[^a-zA-Z0-9]+', '-', ascii_text).strip('-').lower()
    return slug or "untitled"


class SpaceDiskSyncer:
    """Handles file reads, writes, and frontmatter parsing for a mounted space."""

    def __init__(self):
        self._suppressed_paths = set()  # Paths currently being written by Agent-OS to suppress echo

    def compute_hash(self, content: str) -> str:
        return hashlib.sha256(content.strip().encode("utf-8")).hexdigest()

    def parse_markdown_file(self, file_path: str) -> Dict[str, Any]:
        """Reads a .md file, extracts YAML frontmatter (if present) and body."""
        with open(file_path, "r", encoding="utf-8") as f:
            full_text = f.read()

        meta = {}
        body = full_text

        frontmatter_match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", full_text, re.DOTALL)
        if frontmatter_match:
            try:
                meta = yaml.safe_load(frontmatter_match.group(1)) or {}
                body = frontmatter_match.group(2)
            except Exception as e:
                logger.warning(f"Failed to parse frontmatter in '{file_path}': {e}")

        # If title is not in meta, try extracting first # Header
        if "title" not in meta:
            h1_match = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
            meta["title"] = h1_match.group(1).strip() if h1_match else os.path.splitext(os.path.basename(file_path))[0]

        return {
            "meta": meta,
            "body": body,
            "hash": self.compute_hash(body),
        }

    def write_page_to_disk(self, page: Dict[str, Any], space: Dict[str, Any]) -> Optional[str]:
        """
        Writes a page to disk in the space's mount_path.
        Includes YAML frontmatter with agentos_page_id, revision, and metadata.
        Uses atomic writing (.tmp -> rename).
        """
        mount_path = space.get("mount_path")
        if not mount_path or not os.path.isdir(mount_path):
            return None

        title = page.get("title", "Untitled")
        page_id = page["id"]
        order_index = page.get("order_index", 0)
        slug = slugify_vietnamese(title)
        filename = f"{order_index:02d}-{slug}.md" if order_index > 0 else f"{slug}.md"

        target_path = os.path.join(mount_path, filename)
        frontmatter_dict = {
            "agentos_page_id": page_id,
            "agentos_space_id": page["space_id"],
            "title": title,
            "revision": page.get("revision", 1),
            "order_index": order_index,
            "updated_by": page.get("updated_by", "agentos"),
            "updated_at": page.get("updated_at", datetime.utcnow().isoformat())
        }

        frontmatter_str = yaml.dump(frontmatter_dict, allow_unicode=True, default_flow_style=False)
        file_content = f"---\n{frontmatter_str}---\n\n{page.get('content', '')}"

        # Register in suppressed paths to prevent watchdog echo loop
        self._suppressed_paths.add(os.path.abspath(target_path))

        tmp_path = target_path + f".tmp.{os.getpid()}"
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                f.write(file_content)
            os.replace(tmp_path, target_path)

            # Update page's file_relative_path and content_hash in DB
            content_hash = self.compute_hash(page.get("content", ""))
            from src.memory.db import memory_db
            memory_db.space_repo.update_page(page_id, file_relative_path=filename, content_hash=content_hash)

            return target_path
        except Exception as e:
            logger.error(f"Error writing page '{page_id}' to disk at '{target_path}': {e}")
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            return None
        finally:
            # Clear suppression after short debounce
            time.sleep(0.1)
            self._suppressed_paths.discard(os.path.abspath(target_path))

    def on_page_updated(self, page_id: str):
        """Called by SpacesService when a page is created/updated in DB."""
        try:
            from src.spaces.service import spaces_service
            page = spaces_service.get_page(page_id)
            space = spaces_service.get_space(page["space_id"])
            if space.get("mount_path") and space.get("sync_mode") != "db_master":
                self.write_page_to_disk(page, space)
        except Exception as e:
            logger.debug(f"on_page_updated disk sync error: {e}")

    def on_page_deleted(self, page_id: str):
        """Called by SpacesService when a page is deleted in DB."""
        try:
            from src.spaces.service import spaces_service
            page = spaces_service.get_page(page_id)
            space = spaces_service.get_space(page["space_id"])
            mount_path = space.get("mount_path")
            rel_path = page.get("file_relative_path")
            if mount_path and rel_path:
                full_path = os.path.join(mount_path, rel_path)
                if os.path.exists(full_path):
                    self._suppressed_paths.add(os.path.abspath(full_path))
                    os.remove(full_path)
                    self._suppressed_paths.discard(os.path.abspath(full_path))
        except Exception as e:
            logger.debug(f"on_page_deleted disk sync error: {e}")

    def sync_disk_to_space(self, file_path: str, space_id: str) -> Optional[Dict[str, Any]]:
        """
        Synchronizes a modified file from disk into the database.
        Checks for conflicts and bumps revisions.
        """
        abs_path = os.path.abspath(file_path)
        if abs_path in self._suppressed_paths:
            return None

        parsed = self.parse_markdown_file(file_path)
        meta = parsed["meta"]
        body = parsed["body"]
        disk_hash = parsed["hash"]
        title = meta.get("title", os.path.splitext(os.path.basename(file_path))[0])
        page_id = meta.get("agentos_page_id")

        from src.spaces.service import spaces_service
        from src.memory.db import memory_db

        # If page already exists, check revision and content
        if page_id:
            try:
                current_page = spaces_service.get_page(page_id)
                current_hash = current_page.get("content_hash") or self.compute_hash(current_page.get("content", ""))

                # If no content change, skip
                if current_hash == disk_hash:
                    return current_page

                # Check for conflict: if DB content has changed since disk was read
                expected_rev = meta.get("revision")
                if expected_rev is not None and current_page["revision"] > expected_rev:
                    # CONFLICT! Both disk and DB changed
                    logger.warning(f"Conflict detected for page '{page_id}' at '{file_path}'. Creating conflict backup.")
                    conflict_filename = f"{file_path}.conflict.{int(time.time())}.md"
                    with open(conflict_filename, "w", encoding="utf-8") as cf:
                        cf.write(body)

                    # Create a Review Card so user can resolve manually
                    spaces_service.create_review_draft(
                        space_id=space_id,
                        title=f"[Xung đột] {title}",
                        content=body,
                        page_id=page_id,
                        notes=f"Phát hiện xung đột chỉnh sửa từ file ngoài đĩa '{os.path.basename(file_path)}'. Bản sao lưu đã lưu tại {conflict_filename}."
                    )
                    return current_page

                # Normal update
                updated = spaces_service.update_page(
                    page_id=page_id,
                    title=title,
                    content=body,
                    author="disk_sync"
                )
                memory_db.space_repo.update_page(page_id, file_relative_path=os.path.basename(file_path), content_hash=disk_hash)
                logger.info(f"Disk sync: updated page '{page_id}' from '{file_path}'.")
                return updated
            except Exception as e:
                logger.warning(f"Error updating existing page '{page_id}' from disk: {e}")

        # Otherwise, create a new page in the space
        try:
            rel_path = os.path.basename(file_path)
            new_page = spaces_service.create_page(
                space_id=space_id,
                title=title,
                content=body,
                author="disk_sync"
            )
            new_pid = new_page["id"]
            memory_db.space_repo.update_page(new_pid, file_relative_path=rel_path, content_hash=disk_hash)

            # Rewrite file once to inject agentos_page_id frontmatter cleanly
            space = spaces_service.get_space(space_id)
            self.write_page_to_disk(new_page, space)
            logger.info(f"Disk sync: created new page '{new_pid}' from '{file_path}'.")
            return new_page
        except Exception as e:
            logger.error(f"Error creating page from disk file '{file_path}': {e}")
            return None


disk_syncer = SpaceDiskSyncer()


class SpaceFileWatcher:
    """Manages Watchdog filesystem observers for mounted spaces."""

    def __init__(self):
        self.observers = {}  # space_id -> Observer
        self.handlers = {}   # space_id -> FileSystemEventHandler
        self._debounce_times = {}

    def start_watching(self, space_id: str, mount_path: str):
        """Starts watching a mounted directory for changes."""
        if not mount_path or not os.path.isdir(mount_path):
            logger.warning(f"Cannot watch non-existent path: {mount_path}")
            return

        # Stop existing watcher if any
        self.stop_watching(space_id)

        try:
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler

            syncer = disk_syncer

            class MarkdownFileHandler(FileSystemEventHandler):
                def __init__(self, sp_id, parent_watcher):
                    self.sp_id = sp_id
                    self.parent_watcher = parent_watcher

                def on_modified(self, event):
                    if event.is_directory or not event.src_path.endswith(".md"):
                        return
                    if ".conflict." in event.src_path or ".tmp." in event.src_path:
                        return

                    # Debounce 500ms
                    now = time.time()
                    last_time = self.parent_watcher._debounce_times.get(event.src_path, 0)
                    if now - last_time < 0.5:
                        return
                    self.parent_watcher._debounce_times[event.src_path] = now

                    try:
                        syncer.sync_disk_to_space(event.src_path, self.sp_id)
                    except Exception as err:
                        logger.error(f"Error handling file modified '{event.src_path}': {err}")

                def on_created(self, event):
                    self.on_modified(event)

            observer = Observer()
            handler = MarkdownFileHandler(space_id, self)
            observer.schedule(handler, path=mount_path, recursive=False)
            observer.start()

            self.observers[space_id] = observer
            self.handlers[space_id] = handler
            logger.info(f"Started disk watcher for Space '{space_id}' on path '{mount_path}'.")
        except Exception as e:
            logger.error(f"Failed to start file watcher for space '{space_id}': {e}")

    def stop_watching(self, space_id: str):
        """Stops an active observer for a space."""
        if space_id in self.observers:
            try:
                obs = self.observers[space_id]
                obs.stop()
                obs.join(timeout=2.0)
            except Exception as e:
                logger.debug(f"Error stopping watcher for space '{space_id}': {e}")
            finally:
                self.observers.pop(space_id, None)
                self.handlers.pop(space_id, None)

    def start_all_watchers(self):
        """Auto-starts watchers for all spaces with mount_path on app startup."""
        try:
            from src.spaces.service import spaces_service
            spaces = spaces_service.list_spaces()
            for sp in spaces:
                m_path = sp.get("mount_path")
                mode = sp.get("sync_mode", "db_master")
                if m_path and mode != "db_master" and os.path.isdir(m_path):
                    self.start_watching(sp["id"], m_path)
        except Exception as e:
            logger.warning(f"Error auto-starting space watchers: {e}")

    def stop_all_watchers(self):
        """Stops all active observers on app shutdown."""
        for sp_id in list(self.observers.keys()):
            self.stop_watching(sp_id)


space_file_watcher = SpaceFileWatcher()
