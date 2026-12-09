"""
Space Repository — Living Spaces, Pages, Revisions, Locks, and Reviews
"""
import time
import sqlite3
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from src.repositories.base import BaseRepository


class SpaceRepository(BaseRepository):
    # --- Spaces ---
    def create_space(self, space_id: str, name: str, description: str = "", icon: str = "📁", color: str = "#388bfd", mount_path: Optional[str] = None, sync_mode: str = "db_master") -> Dict[str, Any]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO spaces (id, name, description, icon, color, mount_path, sync_mode, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                description = excluded.description,
                icon = excluded.icon,
                color = excluded.color,
                mount_path = excluded.mount_path,
                sync_mode = excluded.sync_mode,
                updated_at = CURRENT_TIMESTAMP
        ''', (space_id, name, description, icon, color, mount_path, sync_mode))
        conn.commit()
        conn.close()
        return {"id": space_id, "name": name, "description": description, "icon": icon, "color": color, "mount_path": mount_path, "sync_mode": sync_mode}

    def get_spaces(self) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM spaces ORDER BY name ASC")
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def get_space(self, space_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM spaces WHERE id = ? LIMIT 1", (space_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def update_space(self, space_id: str, **kwargs) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        fields = []
        vals = []
        for k, v in kwargs.items():
            fields.append(f"{k} = ?")
            vals.append(v)
        if fields:
            fields.append("updated_at = CURRENT_TIMESTAMP")
            vals.append(space_id)
            cursor.execute(f"UPDATE spaces SET {', '.join(fields)} WHERE id = ?", vals)
            conn.commit()
        conn.close()
        return self.get_space(space_id)

    def delete_space(self, space_id: str) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM page_reviews WHERE space_id = ?", (space_id,))
        cursor.execute("DELETE FROM space_pages WHERE space_id = ?", (space_id,))
        cursor.execute("DELETE FROM spaces WHERE id = ?", (space_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # --- Pages ---
    def create_page(self, page_id: str, space_id: str, title: str, content: str = "", parent_id: Optional[str] = None, order_index: int = 0, created_by: str = "user", updated_by: str = "user", file_relative_path: Optional[str] = None, content_hash: Optional[str] = None) -> Dict[str, Any]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO space_pages (id, space_id, parent_id, title, content, revision, order_index, created_by, updated_by, file_relative_path, content_hash, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                content = excluded.content,
                parent_id = excluded.parent_id,
                order_index = excluded.order_index,
                updated_by = excluded.updated_by,
                file_relative_path = excluded.file_relative_path,
                content_hash = excluded.content_hash,
                updated_at = CURRENT_TIMESTAMP
        ''', (page_id, space_id, parent_id, title, content, order_index, created_by, updated_by, file_relative_path, content_hash))
        cursor.execute('''
            INSERT INTO space_page_revisions (page_id, revision, title, content, changed_by)
            VALUES (?, 1, ?, ?, ?)
        ''', (page_id, title, content, created_by))
        conn.commit()
        conn.close()
        return self.get_page(page_id) or {"id": page_id, "space_id": space_id, "title": title, "content": content, "revision": 1, "parent_id": parent_id, "order_index": order_index, "created_by": created_by, "updated_by": updated_by, "file_relative_path": file_relative_path, "content_hash": content_hash}

    def create_space_page(self, page_id: str, space_id: str, title: str, content: str = "", parent_id: Optional[str] = None, created_by: str = "user", **kwargs) -> Dict[str, Any]:
        return self.create_page(page_id=page_id, space_id=space_id, title=title, content=content, parent_id=parent_id, created_by=created_by, **kwargs)

    def get_page(self, page_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM space_pages WHERE id = ? LIMIT 1", (page_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_space_page(self, page_id: str) -> Optional[Dict[str, Any]]:
        return self.get_page(page_id)

    def list_pages(self, space_id: str) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM space_pages WHERE space_id = ? ORDER BY order_index ASC, created_at ASC", (space_id,))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def get_space_pages(self, space_id: str) -> List[Dict[str, Any]]:
        return self.list_pages(space_id)

    def update_page(self, page_id: str, **kwargs) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        fields = []
        vals = []
        for k, v in kwargs.items():
            fields.append(f"{k} = ?")
            vals.append(v)
        if fields:
            fields.append("updated_at = CURRENT_TIMESTAMP")
            vals.append(page_id)
            cursor.execute(f"UPDATE space_pages SET {', '.join(fields)} WHERE id = ?", vals)
            conn.commit()
        conn.close()
        return self.get_page(page_id)

    def update_space_page(self, page_id: str, title: str, content: str, updated_by: str = "user", new_revision: Optional[int] = None) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT revision FROM space_pages WHERE id = ?", (page_id,))
        curr = cursor.fetchone()
        if not curr:
            conn.close()
            return None
        rev = new_revision if new_revision is not None else (curr[0] + 1)
        cursor.execute('''
            UPDATE space_pages
            SET title = ?, content = ?, revision = ?, updated_by = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (title, content, rev, updated_by, page_id))
        cursor.execute('''
            INSERT INTO space_page_revisions (page_id, revision, title, content, changed_by)
            VALUES (?, ?, ?, ?, ?)
        ''', (page_id, rev, title, content, updated_by))
        conn.commit()
        conn.close()
        return self.get_page(page_id)

    def delete_page(self, page_id: str) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM space_page_locks WHERE page_id = ?", (page_id,))
        cursor.execute("DELETE FROM space_page_revisions WHERE page_id = ?", (page_id,))
        cursor.execute("DELETE FROM space_pages WHERE id = ?", (page_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    def delete_space_page(self, page_id: str) -> bool:
        return self.delete_page(page_id)


    # --- Revisions ---
    def save_revision(self, page_id: str, revision_number: int, content: str, author: str = "user", change_summary: str = "", title: str = "") -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO space_page_revisions (page_id, revision, title, content, changed_by, created_at)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ''', (page_id, revision_number, title, content, author))
        rev_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return rev_id

    def get_revisions(self, page_id: str) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM space_page_revisions WHERE page_id = ? ORDER BY revision DESC, created_at DESC", (page_id,))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def get_page_revisions(self, page_id: str) -> List[Dict[str, Any]]:
        return self.get_revisions(page_id)

    # --- Locks ---
    def acquire_lock(self, page_id: str, user_id: str, user_name: str = "", lease_seconds: int = 60) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        now = datetime.utcnow()
        cursor.execute("SELECT * FROM space_page_locks WHERE page_id = ?", (page_id,))
        existing = cursor.fetchone()

        if existing:
            try:
                exp = datetime.strptime(existing["expires_at"], "%Y-%m-%d %H:%M:%S") if isinstance(existing["expires_at"], str) else existing["expires_at"]
                if exp > now and existing["user_id"] != user_id:
                    conn.close()
                    return False
            except Exception:
                pass

        expires_at = (now + timedelta(seconds=lease_seconds)).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute('''
            INSERT INTO space_page_locks (page_id, user_id, user_name, acquired_at, expires_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP, ?)
            ON CONFLICT(page_id) DO UPDATE SET
                user_id = excluded.user_id,
                user_name = excluded.user_name,
                acquired_at = CURRENT_TIMESTAMP,
                expires_at = excluded.expires_at
        ''', (page_id, user_id, user_name, expires_at))
        conn.commit()
        conn.close()
        return True

    def release_lock(self, page_id: str, user_id: str) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM space_page_locks WHERE page_id = ? AND user_id = ?", (page_id, user_id))
        released = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return released

    def check_lock(self, page_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM space_page_locks WHERE page_id = ?", (page_id,))
        row = cursor.fetchone()
        conn.close()
        if not row:
            return None
        d = dict(row)
        try:
            exp = datetime.strptime(d["expires_at"], "%Y-%m-%d %H:%M:%S") if isinstance(d["expires_at"], str) else d["expires_at"]
            if exp <= datetime.utcnow():
                return None
        except Exception:
            pass
        return d

    # --- Page Reviews ---
    def create_page_review(self, review_id: str, space_id: str, title: str, content: str, page_id: Optional[str] = None, notes: str = "", created_by: str = "ai_agent") -> Dict[str, Any]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO page_reviews (id, space_id, page_id, title, content, notes, status, created_by)
            VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
        ''', (review_id, space_id, page_id, title, content, notes, created_by))
        conn.commit()
        conn.close()
        return self.get_page_review(review_id) or {}

    def get_page_review(self, review_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM page_reviews WHERE id = ?", (review_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def update_page_review_status(self, review_id: str, status: str, rejection_reason: str = "") -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE page_reviews
            SET status = ?, rejection_reason = ?, reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (status, rejection_reason, review_id))
        conn.commit()
        conn.close()
        return self.get_page_review(review_id)

    def list_page_reviews(self, space_id: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        query = "SELECT * FROM page_reviews WHERE 1=1"
        params = []
        if space_id:
            query += " AND space_id = ?"
            params.append(space_id)
        if status:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY created_at DESC"
        cursor.execute(query, tuple(params))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    # --- Space Page Chunks (RAG Cache / SQLite Fallback) ---
    def upsert_space_chunk(self, chunk_id: str, page_id: str, space_id: str, chunk_index: int, title: str, content: str, header_path: str = "") -> Dict[str, Any]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO space_page_chunks (id, page_id, space_id, chunk_index, title, content, header_path, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                content = excluded.content,
                header_path = excluded.header_path
        ''', (chunk_id, page_id, space_id, chunk_index, title, content, header_path))
        conn.commit()
        conn.close()
        return {"id": chunk_id, "page_id": page_id, "space_id": space_id, "chunk_index": chunk_index, "title": title, "content": content, "header_path": header_path}

    def delete_chunks_by_page(self, page_id: str) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM space_page_chunks WHERE page_id = ?", (page_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    def search_space_chunks_sqlite(self, query: str, space_id: Optional[str] = None, top_k: int = 5) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        terms = [t.strip() for t in query.split() if t.strip()]
        if not terms:
            conn.close()
            return []
        conditions = []
        params = []
        for term in terms:
            conditions.append("(content LIKE ? OR title LIKE ? OR header_path LIKE ?)")
            p = f"%{term}%"
            params.extend([p, p, p])
        where_clause = " AND ".join(conditions)
        if space_id:
            where_clause = f"space_id = ? AND ({where_clause})"
            params.insert(0, space_id)
        sql = f"SELECT * FROM space_page_chunks WHERE {where_clause} ORDER BY created_at DESC LIMIT ?"
        params.append(top_k)
        cursor.execute(sql, tuple(params))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows
