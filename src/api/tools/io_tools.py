"""File I/O and memory tools for the Agent OS agent."""

import json
import logging
import os
import random
import re
import string
from pathlib import Path
from typing import Optional

from langchain.tools import tool

from src.memory.db import memory_db
from src.safety.checkpoint import create_checkpoint
from src.safety.file_safety import (
    MAX_READ_CHARS,
    check_read_safety,
    check_write_safety,
    global_read_tracker,
)
from src.safety.sandbox import sandbox_execute_python  # noqa: F401
from src.skills.manager import skill_manager  # noqa: F401

logger = logging.getLogger(__name__)


def _json_error(message: str) -> str:
    return json.dumps({"success": False, "error": message}, ensure_ascii=False)


def _find_latest_matching_file(base_dir: Path, clean_p: str) -> Optional[str]:
    if not base_dir.exists() or not clean_p:
        return None
    target_name = Path(clean_p).name
    matches = [p for p in base_dir.rglob(target_name) if p.is_file() and p.as_posix().endswith(clean_p)]
    if not matches:
        return None
    matches.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    return str(matches[0])


def resolve_safe_write_path(path: str) -> str:
    """Redirect relative or temporary file writes using _enforce_temp_path."""
    try:
        from src.agents.harness import _enforce_temp_path

        return _enforce_temp_path(path)
    except Exception:
        return path


def resolve_safe_read_path(path: str) -> str:
    """Resolve a file path for reading, checking as-is, project root, temp and uploads workspaces."""
    if not path:
        return path

    path = path.replace("file://", "").strip().strip("'\"")
    if os.path.exists(path):
        return path

    project_root = Path(__file__).resolve().parent.parent.parent.parent
    base_temp_dir = project_root / "temp"
    base_uploads_dir = project_root / "uploads"

    root_path = project_root / path
    if root_path.exists():
        return str(root_path)

    try:
        from src.agents.harness import _enforce_temp_path

        enforced = _enforce_temp_path(path)
        if os.path.exists(enforced):
            return enforced
    except Exception as err:
        logger.debug(f"[io_tools] _enforce_temp_path fallback skipped for '{path}': {err}")

    for base_dir in (base_temp_dir, base_uploads_dir):
        candidate = base_dir / path
        if candidate.exists():
            return str(candidate)

    clean_p = re.sub(r"^\.?/+", "", path.replace("\\", "/").strip("/"))
    if clean_p.startswith("temp/"):
        clean_p = re.sub(r"^\.?/+", "", clean_p[5:])

    for base_dir in (base_temp_dir, base_uploads_dir):
        if found := _find_latest_matching_file(base_dir, clean_p):
            return found

    return path


@tool
def read_file(file_path: str, offset: int = 1, limit: int = 500) -> str:
    """Reads the content of a file from the filesystem (paginated, with safety guards)."""
    try:
        resolved_path = resolve_safe_read_path(file_path)
        block_msg = check_read_safety(resolved_path)
        if block_msg:
            return json.dumps({"error": block_msg}, ensure_ascii=False)

        track_res = global_read_tracker.track(resolved_path, offset, limit)
        if track_res["status"] == "blocked":
            return json.dumps({"error": track_res["message"]}, ensure_ascii=False)
        if track_res["status"] == "unchanged":
            return json.dumps({"status": "unchanged", "message": track_res["message"]}, ensure_ascii=False)

        with open(resolved_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        total_lines = len(lines)
        start_idx = max(0, offset - 1)
        end_idx = min(total_lines, start_idx + limit)
        content = "".join(f"{i:4d}: {line}" for i, line in enumerate(lines[start_idx:end_idx], start=start_idx + 1))

        if len(content) > MAX_READ_CHARS:
            return json.dumps(
                {
                    "error": f"Read produced {len(content):,} characters which exceeds the safety limit "
                    f"({MAX_READ_CHARS:,} chars). Use a smaller limit."
                },
                ensure_ascii=False,
            )

        res = {
            "path": file_path,
            "total_lines": total_lines,
            "offset": offset,
            "limit": limit,
            "content": content,
        }
        if "warning" in track_res:
            res["_warning"] = track_res["warning"]

        raw_res = json.dumps(res, ensure_ascii=False)
        try:
            from src.agents.tool_result_guard import guard_tool_output

            return guard_tool_output("read_file", raw_res)
        except Exception:
            return raw_res
    except Exception as e:
        return f"Failed to read file: {str(e)}"


@tool
def write_file(file_path: str, content: str, force_run: bool = False, is_temp: bool = False) -> str:
    """Writes content to a file, creating a Shadow Git checkpoint beforehand."""
    try:
        if is_temp:
            filename = os.path.basename(file_path)
            random_prefix = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
            file_path = resolve_safe_write_path(f"tmp_{random_prefix}_{filename}")
        else:
            file_path = resolve_safe_write_path(file_path)

        block_msg = check_write_safety(file_path, force_run=force_run)
        if block_msg:
            return block_msg

        create_checkpoint(file_path, message=f"Pre-write checkpoint for {os.path.basename(file_path)}")

        target_path = os.path.abspath(file_path)
        target_dir = os.path.dirname(target_path)
        os.makedirs(target_dir, exist_ok=True)

        if is_temp:
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(content)
            try:
                from src.agents.harness import register_temp_file

                register_temp_file(target_path)
            except Exception as err:
                logger.debug(f"[io_tools] Failed to register temp file '{target_path}': {err}")
        else:
            random_suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
            temp_copy_path = os.path.join(target_dir, f".tmp_{random_suffix}_{os.path.basename(target_path)}")
            with open(temp_copy_path, "w", encoding="utf-8") as f:
                f.write(content)

            if not os.path.isfile(temp_copy_path):
                raise IOError("Temporary file write failed: file does not exist after writing.")
            if os.path.getsize(temp_copy_path) != len(content.encode("utf-8")):
                raise IOError("Temporary file write verification failed: file size does not match content size.")

            os.replace(temp_copy_path, target_path)

        return f"Successfully wrote to {file_path}"
    except Exception as e:
        return f"Failed to write file: {str(e)}"


@tool
def terminal(command: str) -> str:
    """Executes a shell command safely in sandbox environment."""
    from src.safety.sandbox import safe_terminal_execute

    global_read_tracker.reset_consecutive_reads()
    try:
        if any(cmd in command for cmd in ("rm ", "mv ", "touch ", "mkdir ", ">")):
            create_checkpoint(f"Pre-terminal checkpoint for: {command[:20]}...")

        return safe_terminal_execute(
            command=command,
            cwd=os.getenv("TERMINAL_CWD", os.getcwd()),
            timeout=30,
        )
    except Exception as e:
        return f"Failed to execute command: {str(e)}"


@tool
def update_memory(layer: str, new_content: str) -> str:
    """Updates the agent's MEMORY or USER markdown layer."""
    if layer.upper() not in ("MEMORY", "USER"):
        return "Error: Invalid layer. Can only update MEMORY or USER."

    file_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "memory_layers",
        f"{layer.upper()}.md",
    )
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(new_content)
        clear_prompt_cache_safe()
        return f"Successfully updated {layer.upper()}.md"
    except Exception as e:
        return f"Failed to update memory: {str(e)}"


@tool
def memory(action: str, target: str = "memory", content: Optional[str] = None, old_text: Optional[str] = None) -> str:
    """Save/load durable memory facts (target: 'memory' or 'user')."""
    from src.memory.store import memory_store

    target_lower = target.lower()
    if target_lower not in ("memory", "user"):
        return _json_error(f"Invalid target '{target}'. Use 'memory' or 'user'.")

    action_lower = action.lower()
    try:
        if action_lower == "add":
            if not content:
                return _json_error("Content is required for 'add' action.")
            res = memory_store.add(target_lower, content)
        elif action_lower == "replace":
            if not old_text:
                return _json_error("old_text is required for 'replace' action.")
            if not content:
                return _json_error("content is required for 'replace' action.")
            res = memory_store.replace(target_lower, old_text, content)
        elif action_lower == "remove":
            if not old_text:
                return _json_error("old_text is required for 'remove' action.")
            res = memory_store.remove(target_lower, old_text)
        elif action_lower == "read":
            res = memory_store.read(target_lower)
        else:
            return _json_error(f"Unknown action '{action}'. Use: add, replace, remove, read")

        if res.get("success"):
            clear_prompt_cache_safe()
        return json.dumps(res, ensure_ascii=False)
    except Exception as e:
        return _json_error(str(e))


def clear_prompt_cache_safe():
    """Best-effort cache invalidation after memory changes."""
    try:
        from src.api.main import clear_prompt_cache

        clear_prompt_cache()
    except Exception as ce:  # pragma: no cover - cache is best-effort
        logger.debug(f"Could not clear prompt cache: {ce}")


# ─── Session Search Tool ────────────────────────────────────────────────────────────

@tool
def session_search(query: str, limit: int = 10) -> str:
    """Search through past conversations to find relevant context."""
    from src.memory.session_search import SessionSearch

    return json.dumps(SessionSearch.search(query, limit), ensure_ascii=False)


@tool
def session_scroll(session_id: str, direction: str = "forward", count: int = 5) -> str:
    """Scroll through messages in a specific session."""
    from src.memory.session_search import SessionSearch

    return json.dumps(SessionSearch.scroll(session_id, direction, count), ensure_ascii=False)


@tool
def session_browse(limit: int = 20, search: str = None) -> str:
    """Browse/pick from past sessions."""
    from src.memory.session_search import SessionSearch

    return json.dumps(SessionSearch.browse(limit, search), ensure_ascii=False)


# ─── Learning Journey Tool ────────────────────────────────────────────────────────────

@tool
def journey_list(limit: int = 50) -> str:
    """List the agent's learning journey entries."""
    from src.memory.journey import list_journey

    return json.dumps(list_journey(limit), ensure_ascii=False)


@tool
def journey_delete(entry_id: str) -> str:
    """Delete an entry from the learning journey."""
    from src.memory.journey import delete_from_journey

    return json.dumps(delete_from_journey(entry_id), ensure_ascii=False)


@tool
def journey_edit(entry_id: str, new_content: str) -> str:
    """Edit an entry in the learning journey."""
    from src.memory.journey import edit_journey_entry

    return json.dumps(edit_journey_entry(entry_id, new_content), ensure_ascii=False)


@tool
def query_agent_documents(query: str, project_name: str = "") -> str:
    """Truy vấn kiến thức / thông tin từ tài liệu đã ingest thuộc Project của Agent."""
    try:
        import asyncio
        from poledoc import PoledocClient
        from poledoc.models import Project
        from poledoc.session import SessionLocal

        client = PoledocClient()
        db = SessionLocal()
        try:
            if not project_name:
                active_prof = memory_db.get_active_profile()
                project_name = active_prof.get("name", "default") if active_prof else "default"

            proj = db.query(Project).filter(Project.name == project_name).first()
            if not proj:
                return json.dumps({"error": f"Không tìm thấy dự án tài liệu cho profile '{project_name}'"}, ensure_ascii=False)

            try:
                loop = asyncio.get_running_loop()
                result = loop.run_until_complete(client.query(proj.id, query))
            except RuntimeError:
                result = asyncio.run(client.query(proj.id, query))
            return json.dumps(result, ensure_ascii=False)
        finally:
            db.close()
    except Exception as e:
        logger.error(f"Error querying agent documents: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


def _resolve_book_dir(book_dir: str, project_root: Path, base_temp_dir: Path) -> Path:
    book_path = Path(book_dir)
    if book_path.is_absolute():
        return book_path
    clean_dir = book_dir.replace("\\", "/").strip("/")
    candidates = []
    if clean_dir.startswith("temp/"):
        candidates.append(project_root / clean_dir)
    elif clean_dir.startswith("chats/"):
        candidates.append(base_temp_dir / clean_dir)
    candidates.extend([
        base_temp_dir / "chats" / "book-writer" / clean_dir,
        base_temp_dir / "chats" / clean_dir,
        base_temp_dir / clean_dir,
        project_root / clean_dir,
    ])
    for cand in candidates:
        if cand.exists() and cand.is_dir():
            return cand.resolve()
    return candidates[0].resolve()


def _resolve_merged_output_path(output_file: str, book_path: Path, project_root: Path, base_temp_dir: Path) -> Path:
    if not output_file:
        out_path = book_path / f"{book_path.name}-full.md"
    else:
        clean_out = output_file.replace("\\", "/").strip()
        out_p = Path(clean_out)
        if out_p.is_absolute():
            out_path = out_p.resolve()
        elif clean_out.startswith("temp/"):
            out_path = (project_root / clean_out).resolve()
        elif clean_out.startswith("chats/"):
            out_path = (base_temp_dir / clean_out).resolve()
        elif len(out_p.parts) > 1 and out_p.parts[0] == book_path.name:
            out_path = (book_path / Path(*out_p.parts[1:])).resolve()
        elif "/" not in clean_out:
            out_path = (book_path / clean_out).resolve()
        else:
            out_path = (book_path / out_p.name).resolve()

    if not out_path.resolve().is_relative_to(base_temp_dir):
        out_path = (book_path / Path(output_file).name).resolve()
    return out_path


@tool
def merge_book_chapters(book_dir: str, output_file: str = "") -> str:
    """Gộp tất cả các file chương sách (chapter*.md) trong thư mục sách thành một file Markdown duy nhất theo thứ tự số tự nhiên (1 -> N)."""
    try:
        cwd_path = Path(os.getcwd()).resolve()
        module_root = Path(__file__).resolve().parent.parent.parent.parent
        project_root = cwd_path if (cwd_path / "temp").exists() else module_root
        base_temp_dir = (project_root / "temp").resolve()

        book_path = _resolve_book_dir(book_dir, project_root, base_temp_dir)
        if not book_path.exists() or not book_path.is_dir():
            return f"❌ Thư mục không tồn tại: {book_dir}"

        chapter_files = [
            f
            for f in book_path.iterdir()
            if f.is_file()
            and f.suffix.lower() == ".md"
            and ("chapter" in f.name.lower() or f.name.lower().startswith("ch"))
            and not f.name.lower().endswith("-full.md")
        ]
        if not chapter_files:
            return f"❌ Không tìm thấy file chương nào (chapter*.md) trong thư mục '{book_dir}'."

        def extract_chapter_num(file_path: Path) -> int:
            match = re.search(r"(?:chapter|ch)[-_]?0*(\d+)", file_path.name, re.IGNORECASE)
            return int(match.group(1)) if match else 999999

        sorted_chapters = sorted(chapter_files, key=lambda f: (extract_chapter_num(f), f.name))

        merged_parts = []
        chapter_names = []
        total_words = 0
        total_chars = 0
        for ch_file in sorted_chapters:
            content = ch_file.read_text(encoding="utf-8").strip()
            merged_parts.append(content)
            chapter_names.append(ch_file.name)
            total_words += len(content.split())
            total_chars += len(content)

        full_content = "\n\n---\n\n".join(merged_parts) + "\n"
        out_path = _resolve_merged_output_path(output_file, book_path, project_root, base_temp_dir)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(full_content, encoding="utf-8")

        return (
            f"✅ Đã gộp thành công {len(sorted_chapters)} chương vào file '{out_path}'.\n"
            f"- Tổng số từ: ~{total_words:,} từ ({total_chars:,} ký tự).\n"
            f"- Danh sách chương: {', '.join(chapter_names[:5])}"
            + (f" ... và {len(chapter_names) - 5} chương khác." if len(chapter_names) > 5 else ".")
        )
    except Exception as e:
        logger.error(f"Error in merge_book_chapters: {e}", exc_info=True)
        return f"❌ Lỗi khi gộp chương: {str(e)}"


@tool
def export_to_epub(
    input_path: str,
    output_file: Optional[str] = None,
    title: Optional[str] = None,
    author: Optional[str] = "Tác giả Agent-OS",
    theme: Optional[str] = "novel",
) -> str:
    """Xuất file Markdown hoặc thư mục sách thành file eBook định dạng chuẩn EPUB 3.0 có mục lục (TOC)."""
    try:
        from src.spaces.exporter import convert_markdown_to_epub

        res = convert_markdown_to_epub(
            input_path=input_path,
            output_path=output_file,
            title=title,
            author=author,
            theme_name=theme or "novel",
        )
        return res["summary"]
    except Exception as e:
        logger.error(f"Error in export_to_epub: {e}", exc_info=True)
        return f"❌ Lỗi khi xuất EPUB: {str(e)}"
