import os
import shutil
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

BACKUP_DIR = Path(__file__).resolve().parent.parent.parent / "temp" / ".file_backups"

def create_checkpoint(file_path_or_message: str = None, message: str = "Auto File Backup") -> str:
    """
    Creates an isolated copy of the file inside temp/.file_backups/.
    Avoids repository-level git operations to eliminate data-loss risks.
    Handles legacy calls where message was passed as first argument.
    """
    if not file_path_or_message:
        return "No specific file path provided for backup."
    
    target_path = None
    # Check if first arg is an existing file or path-like
    if os.path.exists(file_path_or_message) or "/" in file_path_or_message or "\\" in file_path_or_message:
        target_path = file_path_or_message
    
    if target_path:
        try:
            p = Path(target_path).resolve()
            if not p.is_file():
                return "File does not exist yet; no pre-write backup needed."
            BACKUP_DIR.mkdir(parents=True, exist_ok=True)
            backup_file = BACKUP_DIR / f"{p.name}.bak"
            shutil.copy2(p, backup_file)
            return f"File checkpoint created successfully: {backup_file.name}"
        except Exception as e:
            logger.warning(f"Failed to create file checkpoint for {target_path}: {e}")
            return f"Backup warning: {e}"
            
    return f"Checkpoint noted: {file_path_or_message}"

def rollback_checkpoint(file_path: str = None) -> str:
    """
    Restores the specified file from temp/.file_backups/.
    NEVER runs destructive 'git reset --hard'.
    """
    if not file_path:
        return "No target file specified for rollback. Repository reset is disabled for safety."
    try:
        p = Path(file_path).resolve()
        backup_file = BACKUP_DIR / f"{p.name}.bak"
        if not backup_file.is_file():
            return f"No backup found for {p.name}."
        shutil.copy2(backup_file, p)
        return f"Restored {p.name} from previous checkpoint successfully."
    except Exception as e:
        logger.error(f"Failed to rollback file {file_path}: {e}")
        return f"Rollback failed: {e}"

