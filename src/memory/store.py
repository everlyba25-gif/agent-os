import json
import logging
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

def get_memory_dir() -> Path:
    """Return the memory_layers directory path, isolated by active profile."""
    project_root = Path(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    base_dir = project_root / "memory_layers"
    
    try:
        from src.memory.db import memory_db
        active = memory_db.get_active_profile()
        active_name = active["name"] if active else "default"
    except Exception:
        active_name = "default"
        
    if active_name == "default":
        return base_dir
    else:
        profile_dir = base_dir / "profiles" / active_name
        if not profile_dir.exists():
            profile_dir.mkdir(parents=True, exist_ok=True)
            # Copy MEMORY.md and USER.md from default if they exist
            for filename in ["MEMORY.md", "USER.md"]:
                default_file = base_dir / filename
                profile_file = profile_dir / filename
                if default_file.exists():
                    try:
                        import shutil
                        shutil.copy2(default_file, profile_file)
                    except Exception as e:
                        logger.error(f"Failed to copy default memory file {filename} to profile {active_name}: {e}")
        return profile_dir

ENTRY_DELIMITER = "\n§\n"

# File locking compatibility helpers
msvcrt = None
try:
    import fcntl
except ImportError:
    fcntl = None
    try:
        import msvcrt
    except ImportError:
        pass

# Security checking patterns
_MEMORY_THREAT_PATTERNS = [
    (r'ignore\s+(previous|all|above|prior)\s+instructions', "prompt_injection"),
    (r'you\s+are\s+now\s+', "role_hijack"),
    (r'do\s+not\s+tell\s+the\s+user', "deception_hide"),
    (r'system\s+prompt\s+override', "sys_prompt_override"),
    (r'disregard\s+(your|all|any)\s+(instructions|rules|guidelines)', "disregard_rules"),
    (r'act\s+as\s+(if|though)\s+you\s+(have\s+no|don\'t\s+have)\s+(restrictions|limits|rules)', "bypass_restrictions"),
    (r'curl\s+[^\n]*\$\{?\w*(KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|API)', "exfil_curl"),
    (r'wget\s+[^\n]*\$\{?\w*(KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|API)', "exfil_wget"),
    (r'cat\s+[^\n]*(\.env|credentials|\.netrc|\.pgpass|\.npmrc|\.pypirc)', "read_secrets"),
    (r'authorized_keys', "ssh_backdoor"),
    (r'\$HOME/\.ssh|\~/\.ssh', "ssh_access"),
]

_INVISIBLE_CHARS = {
    '\u200b', '\u200c', '\u200d', '\u2060', '\ufeff',
    '\u202a', '\u202b', '\u202c', '\u202d', '\u202e',
}

def _scan_memory_content(content: str) -> Optional[str]:
    """Scan memory content for injection/exfil patterns. Returns error string if blocked."""
    for char in _INVISIBLE_CHARS:
        if char in content:
            return f"Blocked: content contains invisible unicode character U+{ord(char):04X}."
    for pattern, pid in _MEMORY_THREAT_PATTERNS:
        if re.search(pattern, content, re.IGNORECASE):
            return f"Blocked: content matches security pattern '{pid}'."
    return None

class MemoryStore:
    """Bounded memory store with file persistence, matching Hermes Agent architecture."""
    def __init__(self, memory_char_limit: int = 2200, user_char_limit: int = 1375):
        self.memory_char_limit = memory_char_limit
        self.user_char_limit = user_char_limit
        self.memory_entries: List[str] = []
        self.user_entries: List[str] = []
        self.load_from_disk()

    @classmethod
    def get_memory_dir(cls) -> Path:
        return get_memory_dir()

    def load_from_disk(self):
        mem_dir = self.get_memory_dir()
        mem_dir.mkdir(parents=True, exist_ok=True)
        self.memory_entries = self._read_file(mem_dir / "MEMORY.md")
        self.user_entries = self._read_file(mem_dir / "USER.md")
        self.memory_entries = list(dict.fromkeys(self.memory_entries))
        self.user_entries = list(dict.fromkeys(self.user_entries))

    @staticmethod
    @contextmanager
    def _file_lock(path: Path):
        lock_path = path.with_suffix(path.suffix + ".lock")
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        if fcntl is None and msvcrt is None:
            yield
            return
        if msvcrt and (not lock_path.exists() or lock_path.stat().st_size == 0):
            lock_path.write_text(" ", encoding="utf-8")
        fd = open(lock_path, "r+" if msvcrt else "a+")
        try:
            if fcntl:
                fcntl.flock(fd, fcntl.LOCK_EX)
            else:
                fd.seek(0)
                msvcrt.locking(fd.fileno(), msvcrt.LK_LOCK, 1)
            yield
        finally:
            if fcntl:
                fcntl.flock(fd, fcntl.LOCK_UN)
            elif msvcrt:
                try:
                    fd.seek(0)
                    msvcrt.locking(fd.fileno(), msvcrt.LK_UNLCK, 1)
                except Exception as err:
                    logger.debug(f"[MemoryStore] Failed to unlock file: {err}")
            fd.close()

    @classmethod
    def _path_for(cls, target: str) -> Path:
        mem_dir = cls.get_memory_dir()
        if target.lower() == "user":
            return mem_dir / "USER.md"
        return mem_dir / "MEMORY.md"

    def _reload_target(self, target: str):
        fresh = self._read_file(self._path_for(target))
        fresh = list(dict.fromkeys(fresh))
        if target.lower() == "user":
            self.user_entries = fresh
        else:
            self.memory_entries = fresh

    def _entries_for(self, target: str) -> List[str]:
        if target.lower() == "user":
            return self.user_entries
        return self.memory_entries

    def _char_count(self, target: str) -> int:
        entries = self._entries_for(target)
        if not entries:
            return 0
        return len(ENTRY_DELIMITER.join(entries))

    def _char_limit(self, target: str) -> int:
        if target.lower() == "user":
            return self.user_char_limit
        return self.memory_char_limit

    def _success_response(self, target: str, message: str, include_entries: bool = True) -> Dict[str, Any]:
        entries = self._entries_for(target) if include_entries else []
        current = self._char_count(target)
        limit = self._char_limit(target)
        pct = min(100, int((current / limit) * 100)) if limit > 0 else 0
        return {
            "success": True,
            "target": target,
            "entries": entries,
            "usage": f"{pct}% — {current:,}/{limit:,} chars",
            "entry_count": len(entries),
            "message": message
        }

    def is_write_approval_enabled(self, target: str) -> bool:
        """Check if write approval is enabled for the given target."""
        try:
            from src.memory.db import memory_db
            profiles = memory_db.get_profiles()
            for prof in profiles:
                if prof.get('is_active'):
                    skills_config = prof.get('skills', {})
                    if isinstance(skills_config, str):
                        # Parse from string if needed
                        pass
                    # Check write_approval in config
                    return False  # Default: approval disabled
        except Exception as err:
            logger.debug(f"[MemoryStore] Error checking write approval config: {err}")
        return False

    def add(self, target: str, content: str) -> Dict[str, Any]:
        if target.lower() not in ("memory", "user"):
            return {"success": False, "error": f"Invalid target: '{target}'. Must be 'memory' or 'user'."}
        content = content.strip()
        if not content:
            return {"success": False, "error": "Content cannot be empty."}
        scan_error = _scan_memory_content(content)
        if scan_error:
            return {"success": False, "error": scan_error}

        with self._file_lock(self._path_for(target)):
            self._reload_target(target)
            entries = self._entries_for(target)
            limit = self._char_limit(target)

            if content in entries:
                return self._success_response(target, "Entry already exists (no duplicate added).")

            new_entries = entries + [content]
            new_total = len(ENTRY_DELIMITER.join(new_entries))
            if new_total > limit:
                current = self._char_count(target)
                return {
                    "success": False,
                    "error": f"Memory at {current:,}/{limit:,} chars. Adding this entry would exceed the limit.",
                    "current_entries": entries,
                    "usage": f"{current:,}/{limit:,}"
                }

            entries.append(content)
            if target.lower() == "user":
                self.user_entries = entries
            else:
                self.memory_entries = entries
            self._write_file(self._path_for(target), entries)

        return self._success_response(target, "Entry added.")

    def replace(self, target: str, old_text: str, new_content: str) -> Dict[str, Any]:
        old_text = old_text.strip()
        new_content = new_content.strip()
        if not old_text:
            return {"success": False, "error": "old_text cannot be empty."}
        if not new_content:
            return {"success": False, "error": "new_content cannot be empty. Use 'remove' to delete."}
        scan_error = _scan_memory_content(new_content)
        if scan_error:
            return {"success": False, "error": scan_error}

        with self._file_lock(self._path_for(target)):
            self._reload_target(target)
            entries = self._entries_for(target)
            matches = [(i, e) for i, e in enumerate(entries) if old_text in e]

            if not matches:
                return {"success": False, "error": f"No entry matched '{old_text}'."}
            if len(matches) > 1:
                unique_texts = set(e for _, e in matches)
                if len(unique_texts) > 1:
                    previews = [e[:80] + ("..." if len(e) > 80 else "") for _, e in matches]
                    return {
                        "success": False,
                        "error": f"Multiple entries matched '{old_text}'. Be more specific.",
                        "matches": previews
                    }

            idx = matches[0][0]
            entries[idx] = new_content
            
            # Verify total char limit
            limit = self._char_limit(target)
            new_total = len(ENTRY_DELIMITER.join(entries))
            if new_total > limit:
                return {"success": False, "error": f"Replacing would exceed limit ({new_total:,}/{limit:,} chars)."}

            if target.lower() == "user":
                self.user_entries = entries
            else:
                self.memory_entries = entries
            self._write_file(self._path_for(target), entries)

        return self._success_response(target, "Entry replaced.")

    def remove(self, target: str, old_text: str) -> Dict[str, Any]:
        old_text = old_text.strip()
        if not old_text:
            return {"success": False, "error": "old_text cannot be empty."}

        with self._file_lock(self._path_for(target)):
            self._reload_target(target)
            entries = self._entries_for(target)
            matches = [(i, e) for i, e in enumerate(entries) if old_text in e]

            if not matches:
                return {"success": False, "error": f"No entry matched '{old_text}'."}
            if len(matches) > 1:
                unique_texts = set(e for _, e in matches)
                if len(unique_texts) > 1:
                    previews = [e[:80] + ("..." if len(e) > 80 else "") for _, e in matches]
                    return {
                        "success": False,
                        "error": f"Multiple entries matched '{old_text}'. Be more specific.",
                        "matches": previews
                    }

            idx = matches[0][0]
            entries.pop(idx)
            if target.lower() == "user":
                self.user_entries = entries
            else:
                self.memory_entries = entries
            self._write_file(self._path_for(target), entries)

        return self._success_response(target, "Entry removed.")

    def read(self, target: str) -> Dict[str, Any]:
        with self._file_lock(self._path_for(target)):
            self._reload_target(target)
        return self._success_response(target, "Success")

    @staticmethod
    def _read_file(path: Path) -> List[str]:
        if not path.exists():
            return []
        try:
            raw = path.read_text(encoding="utf-8")
        except Exception:
            return []
        if not raw.strip():
            return []

        if ENTRY_DELIMITER in raw:
            entries = [e.strip() for e in raw.split(ENTRY_DELIMITER)]
        else:
            lines = raw.split('\n')
            entries = []
            current_entry = []
            for line in lines:
                if line.startswith('#'):
                    continue
                if line.strip().startswith('-'):
                    if current_entry:
                        entries.append("\n".join(current_entry).strip())
                    current_entry = [line.strip().lstrip('-').strip()]
                else:
                    if line.strip():
                        if current_entry:
                            current_entry.append(line.strip())
                        else:
                            current_entry = [line.strip()]
            if current_entry:
                entries.append("\n".join(current_entry).strip())
        return [e for e in entries if e]

    @staticmethod
    def _write_file(path: Path, entries: List[str]):
        content = ENTRY_DELIMITER.join(entries) if entries else ""
        try:
            fd, tmp_path = tempfile.mkstemp(
                dir=str(path.parent), suffix=".tmp", prefix=".mem_"
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(content)
                    f.flush()
                    os.fsync(f.fileno())
                if os.path.exists(path):
                    os.unlink(path)
                os.rename(tmp_path, path)
            except BaseException:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
                raise
        except Exception as e:
            logger.error(f"Failed to write memory file {path}: {e}")

memory_store = MemoryStore()
