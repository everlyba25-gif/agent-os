import json
import logging
import os
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.memory.db import memory_db
from src.safety.sandbox import safe_terminal_execute

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SANDBOXES_BASE_DIR = PROJECT_ROOT / "data" / "sandboxes"


class SandboxManager:
    """
    Manages isolated agent computers/workspaces, strict path traversal guards,
    command execution inside sandbox, and Human Takeover Protocol.
    """

    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = base_dir or SANDBOXES_BASE_DIR
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _record_audit_log(
        self,
        agent_id: str,
        actor_type: str,
        action_type: str,
        detail: str,
        result: str,
    ) -> None:
        memory_db.add_sandbox_audit_log(
            id=f"aud_{uuid.uuid4().hex[:8]}",
            agent_id=agent_id,
            actor_type=actor_type,
            action_type=action_type,
            detail=detail,
            result=result,
        )

    def get_sandbox_dir(self, agent_id: str) -> Path:
        """Returns the canonical root directory of the agent's sandbox."""
        clean_id = agent_id.replace("/", "_").replace("\\", "_").replace("..", "")
        return (self.base_dir / clean_id).resolve()

    def ensure_sandbox(self, agent_id: str) -> str:
        """Ensures the sandbox folder and database registration exist."""
        sbox_path = self.get_sandbox_dir(agent_id)
        sbox_path.mkdir(parents=True, exist_ok=True)

        meta_file = sbox_path / ".sandbox_info.json"
        if not meta_file.exists():
            meta = {
                "agent_id": agent_id,
                "created_at": str(os.path.getctime(str(sbox_path))),
                "isolated": True,
            }
            try:
                with open(meta_file, "w", encoding="utf-8") as f:
                    json.dump(meta, f, indent=2)
            except Exception as e:
                logger.warning(f"Failed to create .sandbox_info.json: {e}")

        try:
            rel_path = str(sbox_path.relative_to(PROJECT_ROOT))
        except ValueError:
            rel_path = str(sbox_path)
        memory_db.get_or_create_sandbox(agent_id, rel_path)
        return str(sbox_path)

    def validate_path(self, agent_id: str, requested_path: str, allow_read_spaces: bool = True) -> Path:
        """
        Validates that requested_path is within the agent's sandbox.
        Raises PermissionError if path traversal is detected.
        """
        sbox_root = self.get_sandbox_dir(agent_id)
        self.ensure_sandbox(agent_id)

        target = Path(requested_path)
        resolved = (sbox_root / target).resolve() if not target.is_absolute() else target.resolve()

        if resolved.is_relative_to(sbox_root):
            return resolved

        if allow_read_spaces:
            shared_spaces_root = (PROJECT_ROOT / "data" / "spaces").resolve()
            if resolved.is_relative_to(shared_spaces_root):
                return resolved

        raise PermissionError(
            f"Path Traversal Blocked: Access to '{requested_path}' outside sandbox '{sbox_root}' is strictly denied."
        )

    def execute_command(self, agent_id: str, command: str, timeout: int = 30) -> str:
        """
        Executes a shell command inside the agent's isolated sandbox directory.
        Rejects execution if agent is currently paused under Human Takeover.
        """
        sbox_dir = self.ensure_sandbox(agent_id)
        sbox_record = memory_db.get_sandbox(agent_id)

        if sbox_record and sbox_record.get("status") == "HUMAN_CONTROL":
            return (
                "EXECUTION_PAUSED: Agent is currently paused under Human Takeover. "
                "Autonomous commands are locked until the operator releases control."
            )

        if ".." in command.replace("\\", "/").split("/"):
            return "Execution Error: BLOCKED: Parent directory traversal ('..') is not permitted in sandbox commands."

        output = safe_terminal_execute(
            command=command,
            cwd=sbox_dir,
            timeout=timeout,
            strict_allowlist=True,
        )
        self._record_audit_log(
            agent_id=agent_id,
            actor_type="AGENT",
            action_type="COMMAND",
            detail=command,
            result=output[:500] if output else "OK",
        )
        return output

    def request_takeover(self, agent_id: str, user_id: str = "user") -> Dict[str, Any]:
        """
        Human operator takes control of the sandbox.
        Pauses autonomous agent execution and grants human PTY access.
        """
        sbox_dir = self.ensure_sandbox(agent_id)
        memory_db.update_sandbox_status(
            agent_id=agent_id,
            status="HUMAN_CONTROL",
            takeover_by=user_id,
        )
        self._record_audit_log(
            agent_id=agent_id,
            actor_type="HUMAN",
            action_type="TAKEOVER",
            detail=f"Human operator '{user_id}' took control of sandbox",
            result="PAUSED",
        )
        return {
            "status": "HUMAN_CONTROL",
            "agent_id": agent_id,
            "sandbox_path": sbox_dir,
            "takeover_by": user_id,
            "message": "Human takeover granted. Agent execution paused.",
        }

    def release_takeover(self, agent_id: str, handover_note: str = "") -> Dict[str, Any]:
        """
        Human operator releases control back to the agent with an optional handover note.
        """
        sbox_dir = self.ensure_sandbox(agent_id)
        memory_db.update_sandbox_status(
            agent_id=agent_id,
            status="RUNNING",
            handover_note=handover_note,
        )
        self._record_audit_log(
            agent_id=agent_id,
            actor_type="HUMAN",
            action_type="RELEASE",
            detail=f"Control released to agent. Note: {handover_note}",
            result="RESUMED",
        )
        return {
            "status": "RUNNING",
            "agent_id": agent_id,
            "sandbox_path": sbox_dir,
            "last_handover_note": handover_note,
            "message": "Control returned to agent. Autonomous loop resumed.",
        }

    def list_files(self, agent_id: str, subpath: str = "") -> List[Dict[str, Any]]:
        """Lists files inside the agent's sandbox safely."""
        target_dir = self.validate_path(agent_id, subpath)
        if not target_dir.exists() or not target_dir.is_dir():
            return []

        sbox_root = self.get_sandbox_dir(agent_id)
        items = []
        for entry in os.scandir(target_dir):
            if entry.name.startswith("."):
                continue
            is_dir = entry.is_dir()
            size = entry.stat().st_size if not is_dir else 0
            rel_to_sbox = str(Path(entry.path).relative_to(sbox_root))
            items.append({
                "name": entry.name,
                "path": rel_to_sbox,
                "is_dir": is_dir,
                "size_bytes": size,
            })
        return sorted(items, key=lambda x: (not x["is_dir"], x["name"]))

    def write_file(self, agent_id: str, filename: str, content: str) -> str:
        """Writes a file inside the agent's sandbox safely."""
        target_file = self.validate_path(agent_id, filename)
        target_file.parent.mkdir(parents=True, exist_ok=True)

        with open(target_file, "w", encoding="utf-8") as f:
            f.write(content)

        self._record_audit_log(
            agent_id=agent_id,
            actor_type="AGENT",
            action_type="FILE_WRITE",
            detail=str(target_file.name),
            result=f"{len(content)} bytes",
        )
        return f"File '{target_file.name}' saved inside sandbox."

    def read_file(self, agent_id: str, filename: str) -> str:
        """Reads a file from the agent's sandbox safely."""
        target_file = self.validate_path(agent_id, filename)
        if not target_file.exists() or not target_file.is_file():
            raise FileNotFoundError(f"File '{filename}' does not exist inside sandbox.")

        with open(target_file, "r", encoding="utf-8", errors="replace") as f:
            return f.read()


sandbox_manager = SandboxManager()
