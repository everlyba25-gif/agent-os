"""
Knowledge Repository — Knowledge Facts, Smart Notes, and User Profiles
"""
import sqlite3
from typing import Optional, List, Dict, Any
from src.repositories.base import BaseRepository


class KnowledgeRepository(BaseRepository):
    # --- Knowledge Facts ---
    def save_knowledge(self, key: str, value: str, category: str = "general") -> Dict[str, Any]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO knowledge (key, value, category, created_at, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                category = excluded.category,
                updated_at = CURRENT_TIMESTAMP
        ''', (key, value, category))
        conn.commit()
        conn.close()
        return {"key": key, "value": value, "category": category}

    def query_knowledge(self, category: Optional[str] = None, key_prefix: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        query = "SELECT * FROM knowledge WHERE 1=1"
        params = []
        if category:
            query += " AND category = ?"
            params.append(category)
        if key_prefix:
            query += " AND key LIKE ?"
            params.append(f"{key_prefix}%")
        query += " ORDER BY id ASC"
        cursor.execute(query, tuple(params))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def delete_knowledge(self, key: str) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM knowledge WHERE key = ?", (key,))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # --- Smart Notes ---
    def save_smart_note(self, note_id: str, title: str, content: str = "") -> Dict[str, Any]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO smart_notes (id, title, content, created_at, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                content = excluded.content,
                updated_at = CURRENT_TIMESTAMP
        ''', (note_id, title, content))
        conn.commit()
        conn.close()
        return {"id": note_id, "title": title, "content": content}

    def create_smart_note(self, note_id: str, title: str, content: str = "") -> Dict[str, Any]:
        return self.save_smart_note(note_id, title, content)

    def update_smart_note(self, note_id: str, title: str, content: str = "") -> Dict[str, Any]:
        return self.save_smart_note(note_id, title, content)

    def get_smart_note(self, note_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM smart_notes WHERE id = ? LIMIT 1", (note_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_smart_notes(self) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM smart_notes ORDER BY updated_at DESC")
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def delete_smart_note(self, note_id: str) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM smart_notes WHERE id = ?", (note_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # --- User Profiles (Cross-Session Memory) ---
    def get_user_profile(self, user_id: str = "default") -> Dict[str, str]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT key, value FROM user_profiles WHERE user_id = ?", (user_id,))
        results = {row[0]: row[1] for row in cursor.fetchall()}
        conn.close()
        return results

    def set_user_profile(self, user_id: str, key: str, value: str):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO user_profiles (user_id, key, value)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, key) DO UPDATE SET value=excluded.value, updated_at=CURRENT_TIMESTAMP
        ''', (user_id, key, value))
        conn.commit()
        conn.close()
