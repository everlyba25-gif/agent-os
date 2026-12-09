"""
Session Search Module - Enables agents to search through conversation history.
Similar to Hermes Agent's session_search tool.
"""

import re
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime

from src.memory.db import memory_db
from src.utils.logging import get_logger

logger = get_logger(__name__)


class SessionSearch:
    """Manages session search functionality for the agent."""

    @staticmethod
    def search(query: str, limit: int = 10, session_id: str = "") -> Dict[str, Any]:
        """
        Search through past conversations.

        Args:
            query: Search query string
            limit: Maximum number of results to return
            session_id: Optional specific session to search in

        Returns:
            Search results with matching sessions and messages
        """
        try:
            conn = memory_db.get_connection()
            conn.row_factory = memory_db.sqlite3.Row if hasattr(memory_db, 'sqlite3') else None
            cursor = conn.cursor()

            # Build query
            where_clause = ""
            params = [query]

            if session_id:
                where_clause = "WHERE session_id = ?"
                params = [session_id]
            else:
                # Use FTS5 for full-text search if available
                where_clause = "WHERE sessions_fts MATCH ?"

            cursor.execute(f"""
                SELECT session_id, role, content, timestamp
                FROM sessions {where_clause}
                ORDER BY timestamp DESC
                LIMIT ?
            """, params + [limit])

            rows = cursor.fetchall()
            conn.close()

            # Aggregate results by session
            sessions_map = {}
            for row in rows:
                if isinstance(row, tuple):
                    sid, role, content, ts = row
                else:
                    sid = row['session_id']
                    role = row['role']
                    content = row['content']
                    ts = row['timestamp']

                if sid not in sessions_map:
                    sessions_map[sid] = {
                        'session_id': sid,
                        'messages': [],
                        'timestamp': ts
                    }
                sessions_map[sid]['messages'].append({
                    'role': role,
                    'content': content[:500] if len(content) > 500 else content
                })

            return {
                'success': True,
                'query': query,
                'results': list(sessions_map.values()),
                'total_results': len(sessions_map)
            }

        except Exception as e:
            logger.error(f"Session search error: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    @staticmethod
    def scroll(session_id: str, direction: str = 'forward', count: int = 5) -> Dict[str, Any]:
        """
        Scroll through messages in a specific session.

        Args:
            session_id: The session to scroll through
            direction: 'forward' or 'backward'
            count: Number of messages to retrieve

        Returns:
            List of messages from the session
        """
        try:
            conn = memory_db.get_connection()
            cursor = conn.cursor()

            order = "ASC" if direction == "forward" else "DESC"
            cursor.execute(f"""
                SELECT id, role, content, timestamp
                FROM sessions
                WHERE session_id = ?
                ORDER BY timestamp {order}
                LIMIT ?
            """, (session_id, count))

            rows = cursor.fetchall()
            conn.close()

            messages = []
            for row in rows:
                messages.append({
                    'id': row[0],
                    'role': row[1],
                    'content': row[2],
                    'timestamp': row[3]
                })

            return {
                'success': True,
                'session_id': session_id,
                'messages': messages
            }

        except Exception as e:
            logger.error(f"Session scroll error: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    @staticmethod
    def browse(limit: int = 20, search: str = None) -> Dict[str, Any]:
        """
        Browse/pick from past sessions.

        Args:
            limit: Max sessions to return
            search: Optional search filter

        Returns:
            List of sessions with metadata
        """
        try:
            sessions = memory_db.get_chat_sessions()
            if search:
                search_lower = search.lower()
                sessions = [s for s in sessions
                          if search_lower in s.get('title', '').lower()
                          or search_lower in s.get('session_id', '').lower()]

            return {
                'success': True,
                'sessions': sessions[:limit],
                'total': len(sessions[:limit])
            }

        except Exception as e:
            logger.error(f"Session browse error: {e}")
            return {
                'success': False,
                'error': str(e)
            }