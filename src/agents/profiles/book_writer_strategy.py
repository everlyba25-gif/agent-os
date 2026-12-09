"""
Book Writer Profile Strategy Module
=====================================
Encapsulates domain-specific heuristics for Book Writer agent:
- Session workspace scanning for written chapters, outlines, and parts.
- State Context and Direct Action resumption prompt generation.
"""

import os
import re
from pathlib import Path
from typing import List
from src.utils.logging import get_logger
from src.agents.strategy import ExecutionStrategy

logger = get_logger(__name__)


class BookWriterStrategy(ExecutionStrategy):
    """Execution strategy specialized for book writing workflows."""

    def build_resumption_prompt(self, session_id: str, base_message: str) -> str:
        return build_book_resumption_prompt(session_id, base_message)



def get_session_workspace_files(session_id: str) -> List[str]:
    """
    Scans memory.db checkpoints for the given session_id to extract all file paths
    created or written to during this session.
    """
    session_files = set()
    project_root = Path(__file__).resolve().parent.parent.parent.parent
    
    try:
        def _get_db():
            import src.memory.db as db_mod
            return db_mod.memory_db

        conn = _get_db().get_connection()
        try:
            c = conn.cursor()
            c.execute("SELECT action_input FROM session_checkpoints WHERE session_id = ?", (session_id,))
            rows = c.fetchall()
            try:
                c.execute("SELECT steps_json FROM agent_runs WHERE session_id = ?", (session_id,))
                rows.extend(c.fetchall())
            except Exception as _exc:
                logger.debug(f"Suppressed exception in book_writer_strategy.py: {_exc}")
        finally:
            conn.close()
        
        path_regex = re.compile(r"(?:temp/[A-Za-z0-9_\-\./]+|[A-Za-z0-9_\-]+/chapter[A-Za-z0-9_\-\.]+\.md)", re.IGNORECASE)
        file_path_regex = re.compile(r'["\']file_path["\']:\s*["\']([^"\']+)["\']', re.IGNORECASE)
        
        for (input_str,) in rows:
            if not input_str:
                continue
            matched_candidates = path_regex.findall(str(input_str)) + file_path_regex.findall(str(input_str))
            for raw_p in matched_candidates:
                clean_p = raw_p.strip("'\" \t\n\r").rstrip(".")
                candidates = [
                    os.path.abspath(clean_p) if os.path.isabs(clean_p) else os.path.abspath(os.path.join(project_root, clean_p)),
                    os.path.abspath(os.path.join(project_root, "temp", "chats", clean_p)),
                    os.path.abspath(os.path.join(project_root, "temp", "chats", "book-writer", clean_p)),
                ]
                for cand in candidates:
                    if os.path.exists(cand) and not os.path.isdir(cand):
                        rel_p = os.path.relpath(cand, project_root)
                        session_files.add(rel_p)
                        break
    except Exception as e:
        logger.error(f"[BookWriterStrategy] Error fetching workspace files for session {session_id}: {e}")
        
    return sorted(list(session_files))


def build_book_resumption_prompt(session_id: str, base_message: str) -> str:
    """
    Constructs a highly structured State Context & Direct Action prompt for continuation commands.
    Extracts session-isolated workspace files, completed chapters, outline file, and exact next target.
    """
    files_in_session = get_session_workspace_files(session_id) if session_id else []
    
    highest_ch = 0
    target_dir = ""
    chapter_files = []
    outline_file = None
    
    for f in files_in_session:
        base = os.path.basename(f)
        if "outline" in base.lower() or "toc" in base.lower() or "plan" in base.lower():
            outline_file = f
            
        m = re.search(r"(?:chapter|part)[_\-]?0*(\d+)", f, re.IGNORECASE)
        if not m:
            m = re.search(r"^(\d+)[_\-][A-Za-z0-9_\-\.]+", base)
        if m:
            ch_num = int(m.group(1))
            chapter_files.append((ch_num, f))
            if ch_num > highest_ch:
                highest_ch = ch_num
                target_dir = os.path.dirname(f)

    resumption_prompt = base_message
    
    is_merge_requested = any(kw in base_message.lower() for kw in ["gộp", "merge", "ghép", "nối", "xuất bản", "export", "bước 1", "full", "toàn bộ"])
    
    space_id = None
    if session_id:
        try:
            def _get_db():
                import src.memory.db as db_mod
                return db_mod.memory_db
            meta = _get_db().get_session(session_id)
            if meta and meta.get("space_id"):
                space_id = meta["space_id"]
        except Exception as _exc:
            logger.debug(f"Suppressed exception in book_writer_strategy.py: {_exc}")

    if is_merge_requested and (target_dir or chapter_files):
        completed_list_str = ", ".join([os.path.basename(pf) for _, pf in sorted(chapter_files)])
        resumption_prompt += (
            f"\n\n[AUTOMATIC TASK RESUMPTION CONTROLLER - MERGE / EXPORT]\n"
            f"📍 SESSION WORKSPACE STATE DETECTED:\n"
            f"- Working Directory: '{target_dir}'\n"
            f"- Completed Chapters ({len(chapter_files)}): [{completed_list_str}]\n\n"
            f"🎯 MERGE ACTION DIRECTIVE: You MUST IMMEDIATELY invoke the tool `merge_book_chapters` with `book_dir='{target_dir}'`.\n\n"
            f"⚠️ STRICT EXECUTION DIRECTIVES:\n"
            f"1. DO NOT read files one by one with `read_file` (this causes repetitive read limits and excessive tokens).\n"
            f"2. DO NOT mention or promise terminal commands (e.g. `cat`, `terminal`, `bash`) because you do not have terminal access.\n"
            f"3. DO NOT output conversational promises like 'Tôi sẽ...' without calling `merge_book_chapters`.\n"
            f"4. You MUST call `merge_book_chapters(book_dir='{target_dir}')` on step 1 now!"
        )
    elif highest_ch > 0:
        next_ch = highest_ch + 1
        has_no_underscore = any(re.search(r"chapter\d+", pf, re.I) for _, pf in chapter_files)
        if has_no_underscore:
            next_file = f"chapter{next_ch:02d}.md"
        else:
            next_file = f"chapter_{next_ch:02d}.md"
        target_path = os.path.join(target_dir, next_file) if target_dir else f"temp/{next_file}"
        completed_list_str = ", ".join([os.path.basename(pf) for _, pf in sorted(chapter_files)])
        
        if space_id:
            action_line = (
                f"3. You MUST IMMEDIATELY invoke `write_file` or `review_space_page` to create and write Chapter {next_ch} into '{target_path}' on step 1!\n"
                f"   (Tip: Calling `review_space_page(title='Chương {next_ch}', content=chapter_content, space_id='{space_id}')` displays an Interactive Review Card on user's Living Canvas!)\n\n"
            )
        else:
            action_line = (
                f"3. You MUST IMMEDIATELY invoke `write_file` to create and write Chapter {next_ch} into '{target_path}' on step 1!\n\n"
            )

        resumption_prompt += (
            f"\n\n[AUTOMATIC TASK RESUMPTION CONTROLLER]\n"
            f"📍 SESSION WORKSPACE STATE DETECTED:\n"
            f"- Working Directory: '{target_dir}'\n"
            f"- Completed Chapters ({len(chapter_files)}): [{completed_list_str}]\n"
            f"- Outline File: '{outline_file if outline_file else 'None detected'}'\n\n"
            f"🎯 NEXT ACTION DIRECTIVE: Write Chapter {next_ch} into file '{target_path}'.\n\n"
            f"⚠️ STRICT EXECUTION DIRECTIVES:\n"
            f"1. DO NOT run read-only terminal commands or search directories.\n"
            f"2. DO NOT output conversational promises like 'Tôi sẽ...' without modifying files.\n"
            f"{action_line}"
            f"🛡️ [SYSTEM GOAL RE-ALIGNMENT GUARD]:\n"
            f"- DO NOT perform duplicate web searches or create items exceeding the count requested in the original prompt.\n"
            f"- If the required count (e.g. 10 items/articles) or scope has been satisfied, focus strictly on consolidating, formatting, and returning the final output!"
        )
    elif outline_file:
        target_dir = os.path.dirname(outline_file)
        next_file = "chapter01.md"
        target_path = os.path.join(target_dir, next_file) if target_dir else f"temp/{next_file}"
        if space_id:
            action_line = (
                f"3. You MUST IMMEDIATELY invoke `write_file` or `review_space_page` to draft Chapter 1 into '{target_path}' on step 1!\n\n"
            )
        else:
            action_line = (
                f"3. You MUST IMMEDIATELY invoke `write_file` to draft Chapter 1 into '{target_path}' on step 1!\n\n"
            )
        resumption_prompt += (
            f"\n\n[AUTOMATIC TASK RESUMPTION CONTROLLER]\n"
            f"📍 SESSION WORKSPACE STATE DETECTED:\n"
            f"- Working Directory: '{target_dir}'\n"
            f"- Outline File: '{outline_file}'\n"
            f"- Completed Chapters: [None yet]\n\n"
            f"🎯 NEXT ACTION DIRECTIVE: Begin writing Chapter 1 into file '{target_path}'.\n\n"
            f"⚠️ STRICT EXECUTION DIRECTIVES:\n"
            f"1. DO NOT run read-only terminal commands or search directories.\n"
            f"2. DO NOT output conversational promises like 'Tôi sẽ...' without modifying files.\n"
            f"{action_line}"
            f"🛡️ [SYSTEM GOAL RE-ALIGNMENT GUARD]:\n"
            f"- Focus strictly on drafting Chapter 1 in full based on the outline."
        )
    else:
        if space_id:
            available_tools_hint = f"`write_file`, `review_space_page` (Living Space '{space_id}'), `run_skill`, `merge_book_chapters`"
        else:
            available_tools_hint = "`write_file`, `run_skill`, `merge_book_chapters`"

        resumption_prompt += (
            f"\n\n[AUTOMATIC TASK RESUMPTION CONTROLLER]\n"
            f"📍 SESSION WORKSPACE FILES: {files_in_session}\n"
            f"🎯 INSTRUCTION: Identify the next uncompleted task/step in your plan and IMMEDIATELY invoke tools ({available_tools_hint}) to perform the action NOW!\n\n"
            f"🛡️ [SYSTEM GOAL RE-ALIGNMENT GUARD]:\n"
            f"- DO NOT perform duplicate web searches or create items exceeding the count requested in the original prompt.\n"
            f"- DO NOT output conversational promises like 'Tôi sẽ...' without calling tools.\n"
            f"- DO NOT mention terminal or shell commands."
        )
        
    return resumption_prompt
