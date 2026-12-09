"""
Learning Journey Module - Tracks what the agent has learned over time.
Similar to Hermes Agent's journey feature.
"""

import json
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path

from src.memory.store import memory_store, get_memory_dir
from src.utils.logging import get_logger

logger = get_logger(__name__)


class LearningJourney:
    """Manages the agent's learning journey history."""

    @property
    def journey_file(self) -> Path:
        return get_memory_dir() / "learning_journey.json"

    def _load_journey(self) -> List[Dict[str, Any]]:
        """Load journey history from disk."""
        if not self.journey_file.exists():
            return []
        try:
            with open(self.journey_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load journey: {e}")
            return []

    def _save_journey(self, entries: List[Dict[str, Any]]) -> bool:
        """Save journey history to disk."""
        try:
            self.journey_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.journey_file, 'w', encoding='utf-8') as f:
                json.dump(entries, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            logger.error(f"Failed to save journey: {e}")
            return False

    def add_memory_entry(self, content: str) -> Dict[str, Any]:
        """Add a memory entry to the journey."""
        journey = self._load_journey()
        entry = {
            'id': f"memory:{uuid.uuid4().hex[:8]}",
            'type': 'memory',
            'content': content[:500] if len(content) > 500 else content,
            'timestamp': datetime.utcnow().isoformat() + 'Z'
        }
        journey.insert(0, entry)
        self._save_journey(journey)

        return {
            'success': True,
            'entry': entry,
            'message': f"Entry added to learning journey: {entry['id']}"
        }

    def list_entries(self, limit: int = 50) -> Dict[str, Any]:
        """List journey entries."""
        journey = self._load_journey()
        return {
            'success': True,
            'entries': journey[:limit],
            'count': len(journey),
            'entry_count': len(journey),
            'message': f"Listed {min(len(journey), limit)} entries from journey"
        }

    def delete_entry(self, entry_id: str) -> Dict[str, Any]:
        """Delete a journey entry."""
        journey = self._load_journey()
        original_count = len(journey)

        journey = [e for e in journey if e.get('id') != entry_id]

        if len(journey) == original_count:
            return {
                'success': False,
                'error': f"Entry not found: {entry_id}"
            }

        self._save_journey(journey)

        return {
            'success': True,
            'deleted_id': entry_id,
            'message': f"Deleted entry: {entry_id}"
        }

    def edit_entry(self, entry_id: str, new_content: str) -> Dict[str, Any]:
        """Edit a journey entry."""
        journey = self._load_journey()

        for entry in journey:
            if entry.get('id') == entry_id:
                entry['content'] = new_content[:500] if len(new_content) > 500 else new_content
                entry['updated_at'] = datetime.utcnow().isoformat() + 'Z'
                self._save_journey(journey)

                return {
                    'success': True,
                    'entry': entry,
                    'message': f"Entry updated: {entry_id}"
                }

        return {
            'success': False,
            'error': f"Entry not found: {entry_id}"
        }


# API-compatible functions
journey = LearningJourney()


def add_to_journey(content: str) -> Dict[str, Any]:
    """Add an entry to the learning journey."""
    return journey.add_memory_entry(content)


def list_journey(limit: int = 50) -> Dict[str, Any]:
    """List journey entries."""
    return journey.list_entries(limit)


def delete_from_journey(entry_id: str) -> Dict[str, Any]:
    """Delete a journey entry."""
    return journey.delete_entry(entry_id)


def edit_journey_entry(entry_id: str, new_content: str) -> Dict[str, Any]:
    """Edit a journey entry."""
    return journey.edit_entry(entry_id, new_content)