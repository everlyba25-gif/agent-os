import os
import json
import time
import threading
import logging
from collections import OrderedDict
from pathlib import Path
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

# --- Guard constants ---

MAX_READ_CHARS = 100_000

BLOCKED_DEVICE_PATHS = {
    "/dev/zero", "/dev/random", "/dev/urandom", "/dev/full",
    "/dev/stdin", "/dev/tty", "/dev/console",
    "/dev/stdout", "/dev/stderr",
    "/dev/fd/0", "/dev/fd/1", "/dev/fd/2"
}

SENSITIVE_WRITE_PREFIXES = (
    "/etc/", "/boot/", "/usr/lib/systemd/",
    "/private/etc/", "/private/var/"
)

SENSITIVE_WRITE_EXACT = {
    "/var/run/docker.sock", "/run/docker.sock"
}

CREDENTIAL_FILES = {
    ".env", ".env.local", ".env.development", ".env.production",
    ".env.test", ".env.staging", ".envrc",
    ".encryption_key", "id_rsa", "id_ed25519", "id_ecdsa",
    "known_hosts", ".netrc", ".npmrc", ".pypirc",
    "auth.json", "auth.lock", ".anthropic_oauth.json",
    "webhook_subscriptions.json", "credentials.json"
}

SENSITIVE_EXTENSIONS = {
    ".db", ".sqlite", ".sqlite3", ".db-wal", ".db-shm",
    ".key", ".pem", ".p12", ".pfx"
}

# --- Checking Functions ---

def is_blocked_device(path: str) -> bool:
    normalized = os.path.expanduser(path)
    if normalized in BLOCKED_DEVICE_PATHS:
        return True
    if normalized.startswith("/proc/") and normalized.endswith(("/fd/0", "/fd/1", "/fd/2")):
        return True
    if normalized.startswith("/proc/") and normalized.endswith(("/environ", "/cmdline", "/maps")):
        return True
    
    try:
        resolved = os.path.realpath(normalized)
        if resolved != normalized and resolved in BLOCKED_DEVICE_PATHS:
            return True
    except (OSError, ValueError):
        pass
    
    return False

def check_read_safety(path: str) -> Optional[str]:
    """Return an error message if the read is blocked, None if safe."""
    if is_blocked_device(path):
        return f"Cannot read '{path}': this is a device file that would block or produce infinite output."
        
    try:
        resolved = Path(path).expanduser().resolve()
    except Exception:
        resolved = Path(path)
        
    # Block binary files (simple extension check)
    binary_extensions = {".jpg", ".png", ".gif", ".pdf", ".mp4", ".mp3", ".zip", ".tar", ".gz", ".pyc", ".so", ".dll", ".exe"}
    if resolved.suffix.lower() in binary_extensions:
        return f"Cannot read binary file '{path}'. Please use other tools for binary inspection."
        
    # Block sensitive database and key files
    if resolved.suffix.lower() in SENSITIVE_EXTENSIONS:
        return f"Access denied: {path} is a sensitive database or key file and cannot be read directly."

    # Block credentials (including .env* backups except .env.example)
    if resolved.name in CREDENTIAL_FILES or (
        resolved.name.startswith(".env") and resolved.name != ".env.example"
    ):
        return f"Access denied: {path} is a secret-bearing environment/credential file and cannot be read to prevent credential leakage. Please read .env.example instead."
        
    return None

def check_write_safety(path: str, force_run: bool = False) -> Optional[str]:
    """Return an error message if the write is blocked, None if safe."""
    try:
        resolved = os.path.realpath(os.path.expanduser(path))
    except Exception:
        resolved = path
        
    normalized = os.path.normpath(os.path.expanduser(path))
    
    err = f"Refusing to write to sensitive system path: {path}. Operation blocked by safety policy."
    
    for prefix in SENSITIVE_WRITE_PREFIXES:
        if resolved.startswith(prefix) or normalized.startswith(prefix):
            return err
            
    if resolved in SENSITIVE_WRITE_EXACT or normalized in SENSITIVE_WRITE_EXACT:
        return err
        
    # App Source Code Protection (Cross-Profile Equivalent)
    if not force_run:
        # Check if they are trying to overwrite E-PAA's own agent-os code
        app_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        if resolved.startswith(os.path.join(app_root, "src")):
            return f"Soft Guard: You are attempting to modify the Agent OS core source code ({path}). To prevent breaking yourself, this is blocked by default. If the user explicitly requested this change, you must pass `force_run=True` to write_file."
            
    return None

# --- Deduplication and Loop Tracker ---

def _resolve_read_scope(
    tenant_id: Optional[str] = None,
    session_id: Optional[str] = None,
) -> Tuple[str, str]:
    """Resolve active (tenant_id, session_id) scope from contextvars with safe defaults."""
    resolved_tenant = tenant_id
    if not resolved_tenant:
        try:
            from src.safety.tenant import get_current_tenant
            resolved_tenant = get_current_tenant()
        except Exception:
            resolved_tenant = "default"

    resolved_session = session_id
    if not resolved_session:
        try:
            from src.api.chat.state import current_session_id
            resolved_session = current_session_id.get() or "default"
        except Exception:
            resolved_session = "default"

    return (str(resolved_tenant or "default"), str(resolved_session or "default"))


class _ScopeReadState:
    def __init__(self):
        self.last_key = None
        self.consecutive = 0
        self.dedup: OrderedDict = OrderedDict()  # key -> mtime
        self.dedup_hits: dict = {}  # key -> hits count
        self.last_access: float = time.monotonic()


class ReadTracker:
    """
    Thread-safe ReadTracker isolated per (tenant_id, session_id) with LRU and TTL eviction.
    """

    def __init__(
        self,
        max_scopes: int = 512,
        ttl_seconds: float = 3600.0,
        max_entries_per_scope: int = 256,
    ):
        self.max_scopes = max(1, max_scopes)
        self.ttl_seconds = max(1.0, ttl_seconds)
        self.max_entries_per_scope = max(1, max_entries_per_scope)
        self._scopes: OrderedDict[Tuple[str, str], _ScopeReadState] = OrderedDict()
        self._lock = threading.RLock()

    def _evict_expired_locked(self, now: float) -> None:
        expired = [
            k for k, st in self._scopes.items()
            if (now - st.last_access) > self.ttl_seconds
        ]
        for k in expired:
            self._scopes.pop(k, None)

    def _get_scope_state(
        self,
        tenant_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> _ScopeReadState:
        scope_key = _resolve_read_scope(tenant_id=tenant_id, session_id=session_id)
        now = time.monotonic()
        with self._lock:
            self._evict_expired_locked(now)
            state = self._scopes.get(scope_key)
            if state is None:
                while len(self._scopes) >= self.max_scopes:
                    self._scopes.popitem(last=False)
                state = _ScopeReadState()
                self._scopes[scope_key] = state
            else:
                self._scopes.move_to_end(scope_key)
                state.last_access = now
            return state

    @property
    def last_key(self):
        return self._get_scope_state().last_key

    @last_key.setter
    def last_key(self, value):
        self._get_scope_state().last_key = value

    @property
    def consecutive(self) -> int:
        return self._get_scope_state().consecutive

    @consecutive.setter
    def consecutive(self, value: int):
        self._get_scope_state().consecutive = value

    @property
    def dedup(self) -> OrderedDict:
        return self._get_scope_state().dedup

    @property
    def dedup_hits(self) -> dict:
        return self._get_scope_state().dedup_hits

    def track(
        self,
        path: str,
        offset: int,
        limit: int,
        tenant_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> dict:
        """
        Tracks read calls within the active (tenant_id, session_id) scope.
        Returns a dict containing:
        - "status": "blocked" / "unchanged" / "proceed"
        - "message": The warning/error string.
        """
        try:
            resolved_str = str(Path(path).expanduser().resolve())
        except Exception:
            resolved_str = path

        dedup_key = (resolved_str, offset, limit)
        read_key = ("read", path, offset, limit)

        with self._lock:
            state = self._get_scope_state(tenant_id=tenant_id, session_id=session_id)

            # Check dedup
            cached_mtime = state.dedup.get(dedup_key)
            if cached_mtime is not None:
                try:
                    current_mtime = os.path.getmtime(resolved_str)
                    if current_mtime == cached_mtime:
                        state.dedup.move_to_end(dedup_key)
                        hits = state.dedup_hits.get(dedup_key, 0) + 1
                        state.dedup_hits[dedup_key] = hits
                        if hits >= 2:
                            return {
                                "status": "blocked",
                                "message": f"BLOCKED: You have called read_file on this exact region {hits+1} times and the file has NOT changed. STOP calling read_file for this path — the content from your earlier result is still current."
                            }
                        return {
                            "status": "unchanged",
                            "message": "File unchanged since last read. The content from the earlier read_file result in this conversation is still current — refer to that instead of re-reading."
                        }
                except OSError:
                    pass

            # Register new read
            state.dedup_hits.pop(dedup_key, None)

            if state.last_key == read_key:
                state.consecutive += 1
            else:
                state.last_key = read_key
                state.consecutive = 1

            count = state.consecutive

            try:
                mtime_val = os.path.getmtime(resolved_str)
                while len(state.dedup) >= self.max_entries_per_scope and dedup_key not in state.dedup:
                    evicted_key, _ = state.dedup.popitem(last=False)
                    state.dedup_hits.pop(evicted_key, None)
                state.dedup[dedup_key] = mtime_val
                state.dedup.move_to_end(dedup_key)
            except OSError:
                pass

            if count >= 4:
                return {
                    "status": "blocked",
                    "message": f"BLOCKED: You have read this exact file region {count} times in a row. The content has NOT changed. STOP re-reading and proceed with your task."
                }
            elif count >= 3:
                return {
                    "status": "proceed",
                    "warning": f"WARNING: You have read this exact file region {count} times consecutively. If you are stuck in a loop, stop reading and proceed with writing or responding."
                }

            return {"status": "proceed"}

    def reset_consecutive_reads(
        self,
        tenant_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ):
        with self._lock:
            state = self._get_scope_state(tenant_id=tenant_id, session_id=session_id)
            state.last_key = None
            state.consecutive = 0
            state.dedup.clear()
            state.dedup_hits.clear()


global_read_tracker = ReadTracker()
