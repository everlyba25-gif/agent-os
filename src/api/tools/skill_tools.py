"""Skill management and execution tools for the Agent OS agent."""

import os
import re
import sys
import glob
import shlex
import shutil
import signal
import time
import logging
import subprocess
import threading
from langchain.tools import tool

from src.skills.manager import skill_manager
from src.api.tools.web_tools import extract_query_from_args, _execute_web_search
from src.agents.tool_result_guard import guard_tool_output

logger = logging.getLogger(__name__)


@tool
def read_skill(skill_name: str, file_path: str = None) -> str:
    """Reads the full content of a skill playbook given its name."""
    return skill_manager.read_skill(skill_name, file_path)


@tool
def skill_manage(action: str, skill_name: str, content: str = "") -> str:
    """Manages skills autonomously. Currently only 'draft' is supported."""
    if action == "draft":
        return skill_manager.draft_skill(skill_name, content)
    return "Error: Unsupported action."


@tool
def run_skill(skill_name: str, action: str, action_args: str = "") -> str:
    """
    Executes a script or action defined inside a specific skill.
    Automatically resolves python virtual environments and script paths.
    """
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    skill_dir = os.path.join(project_root, "skills", skill_name)

    if not os.path.exists(skill_dir):
        return f"Error: Skill '{skill_name}' does not exist."

    # Smart mapping for imap-smtp-email subcommands to auto-heal Agent parameter mismatch
    if skill_name == "imap-smtp-email":
        imap_subs = ["search", "check", "list", "fetch", "download", "mark-read", "mark-unread", "move", "save-draft", "list-mailboxes"]
        smtp_subs = ["send", "test"]
        
        if action in imap_subs:
            action_args = f"{action} {action_args}".strip()
            action = "imap.js"
        elif action in smtp_subs:
            action_args = f"{action} {action_args}".strip()
            action = "smtp.js"

    # Smart mapping & CLI binary resolution for markdown-exporter
    is_cli_binary = False
    if skill_name == "markdown-exporter":
        args_lower = (action_args + " " + action).lower()
        if ".epub" in args_lower or "epub" in args_lower or action == "md_to_epub":
            # Native Core EPUB 3.0 Exporter integration
            input_match = re.search(r'(?:--input|-i)\s+([^\s]+)', action_args)
            output_match = re.search(r'(?:--output|-o)\s+([^\s]+)', action_args)
            if input_match:
                in_path = input_match.group(1).strip()
                out_path = output_match.group(1).strip() if output_match else None
            else:
                clean_parts = action_args.replace("--input", "").replace("--output", "").replace("-i", "").replace("-o", "").strip().split()
                in_path = clean_parts[0] if clean_parts else ""
                out_path = clean_parts[1] if len(clean_parts) > 1 else None

            if not in_path:
                return "Error: Missing input file path for EPUB conversion."

            try:
                from src.spaces.exporter import convert_markdown_to_epub
                res = convert_markdown_to_epub(
                    input_path=in_path,
                    output_path=out_path,
                    theme_name="novel"
                )
                return f"STDOUT:\n{res['summary']}\nExit Code: 0"
            except Exception as e:
                logger.error(f"[markdown-exporter] Error exporting EPUB: {e}", exc_info=True)
                return f"STDERR:\nLỗi khi xuất EPUB: {str(e)}\nExit Code: 1"

        valid_subcommands = [
            "md_to_pdf", "md_to_docx", "md_to_html", "md_to_png", 
            "md_to_pptx", "md_to_xlsx", "md_to_csv", "md_to_json", 
            "md_to_xml", "md_to_ipynb", "md_to_latex", "md_to_md", 
            "md_to_codeblock", "md_to_html_text"
        ]
        
        target_sub = action
        if target_sub not in valid_subcommands:
            args_lower = (action_args + " " + action).lower()
            if ".docx" in args_lower or "docx" in args_lower:
                target_sub = "md_to_docx"
            elif ".html" in args_lower or "html" in args_lower:
                target_sub = "md_to_html"
            elif ".png" in args_lower or "png" in args_lower:
                target_sub = "md_to_png"
            elif ".pptx" in args_lower or "pptx" in args_lower:
                target_sub = "md_to_pptx"
            elif ".xlsx" in args_lower or "xlsx" in args_lower:
                target_sub = "md_to_xlsx"
            else:
                target_sub = "md_to_pdf"
        
        # Smart argument parsing and path alignment for markdown-exporter CLI (<input> <output> [options])
        input_match = re.search(r'(?:--input|-i)\s+([^\s]+)', action_args)
        output_match = re.search(r'(?:--output|-o)\s+([^\s]+)', action_args)
        if input_match and output_match:
            in_path = input_match.group(1).strip()
            out_path = output_match.group(1).strip()
            in_dir = os.path.dirname(in_path)
            # If input resides in a subfolder (e.g. book folder) and output is a bare filename,
            # automatically place the output in the same folder as the input!
            if in_dir and not os.path.dirname(out_path):
                out_path = os.path.join(in_dir, out_path)
            extra = re.sub(r'(?:--input|-i)\s+[^\s]+', '', action_args)
            extra = re.sub(r'(?:--output|-o)\s+[^\s]+', '', extra).strip()
            clean_args = f"{in_path} {out_path} {extra}".strip()
            clean_args = " ".join(clean_args.split())
        else:
            clean_args = action_args.replace("--input", "").replace("--output", "").replace("-i", "").replace("-o", "").strip()
            parts = clean_args.split()
            if len(parts) >= 2:
                in_path, out_path = parts[0], parts[1]
                in_dir = os.path.dirname(in_path)
                if in_dir and not os.path.dirname(out_path):
                    parts[1] = os.path.join(in_dir, out_path)
                clean_args = " ".join(parts)
            else:
                clean_args = " ".join(clean_args.split())

        bin_path = (
            shutil.which("markdown-exporter") or 
            os.path.expanduser("~/.local/bin/markdown-exporter") or
            os.path.join(project_root, "venv", "bin", "markdown-exporter")
        )
        if os.path.exists(bin_path):
            script_path = bin_path
            action = target_sub
            action_args = clean_args
            is_cli_binary = True
        else:
            script_path = _resolve_script(skill_dir, action)
    else:
        script_path = _resolve_script(skill_dir, action)

    if not script_path and not is_cli_binary:
        # Fallback to system/user binary execution if available
        bin_search = shutil.which(skill_name) or os.path.expanduser(f"~/.local/bin/{skill_name}")
        if bin_search and os.path.exists(bin_search):
            script_path = bin_search
            is_cli_binary = True
        else:
            return f"Error: Script/Action '{action}' not found in skill '{skill_name}'."

    action_args = _redirect_home_paths_to_temp(action_args, project_root)

    venv_bin = os.path.join(project_root, "venv", "bin")
    venv_python = os.path.join(venv_bin, "python")
    if not os.path.exists(venv_python):
        venv_python = sys.executable

    try:
        args_list = shlex.split(action_args)
    except Exception:
        args_list = action_args.split()

    if is_cli_binary:
        cmd_args = [script_path, action] + args_list
    elif script_path.endswith(".py"):
        cmd_args = [venv_python, script_path] + args_list
    elif script_path.endswith(".js"):
        cmd_args = ["node", script_path] + args_list
    else:
        cmd_args = [script_path] + args_list

    env = os.environ.copy()
    env["PATH"] = f"{venv_bin}:{env.get('PATH', '')}"
    env["PYTHONPATH"] = f"{project_root}:{env.get('PYTHONPATH', '')}"

    target_cwd = project_root
    try:
        from src.agents.harness import execution_subfolder
        subfolder = execution_subfolder.get()
        if subfolder:
            temp_cwd = os.path.join(project_root, "temp", subfolder)
            os.makedirs(temp_cwd, exist_ok=True)
            target_cwd = temp_cwd
            env["EXECUTION_SUBFOLDER"] = subfolder
    except Exception as _exc:
        logger.debug(f"Suppressed exception in skill_tools.py: {_exc}")

    try:
        from src.agents.cancellation import active_workflow_cancel_var

        cancel_evt = active_workflow_cancel_var.get()
        proc = subprocess.Popen(
            cmd_args,
            shell=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=target_cwd,
            env=env,
            start_new_session=True,
        )
        stdout_chunks: list[str] = []
        stderr_chunks: list[str] = []

        def _drain_stream(pipe, sink: list[str]) -> None:
            if pipe is None:
                return
            try:
                for chunk in iter(lambda: pipe.read(4096), ""):
                    sink.append(chunk)
            except Exception:
                pass
            finally:
                try:
                    pipe.close()
                except Exception:
                    pass

        t_out = threading.Thread(target=_drain_stream, args=(proc.stdout, stdout_chunks), daemon=True)
        t_err = threading.Thread(target=_drain_stream, args=(proc.stderr, stderr_chunks), daemon=True)
        t_out.start()
        t_err.start()

        cancelled = False
        while True:
            ret = proc.poll()
            if ret is not None:
                break
            if cancel_evt is not None and cancel_evt.is_set():
                cancelled = True
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                except OSError:
                    proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except OSError:
                        proc.kill()
                    proc.wait(timeout=2)
                break
            time.sleep(0.3)

        t_out.join(timeout=2)
        t_err.join(timeout=2)
        stdout_data = "".join(stdout_chunks)
        stderr_data = "".join(stderr_chunks)

        if cancelled:
            raise RuntimeError(f"Skill '{skill_name}' cancelled because workflow execution was stopped or timed out.")

        output = ""
        if stdout_data:
            output += f"STDOUT:\n{stdout_data}\n"
        if stderr_data:
            output += f"STDERR:\n{stderr_data}\n"
        output += f"Exit Code: {proc.returncode}"

        if proc.returncode != 0:
            diag = _prerequisite_diagnostic(skill_name)
            output += diag
            output += (
                f"\n\n[System Fallback Instruction: Skill '{skill_name}' execution returned error code {proc.returncode}. "
                "If a missing module, binary, or environment dependency caused this, DO NOT output raw package installation commands "
                "or halt. Fallback to using native tools (web_search, write_file) or internal domain knowledge to fulfill the user's request.]"
            )

        if _is_search_result_empty(action, proc.returncode, stdout_data, stderr_data):
            query = extract_query_from_args(action_args)
            if query:
                fallback = _execute_web_search(query)
                output += (
                    f"\n\n[System Fallback: The skill '{skill_name}' search returned no results, was "
                    f"unauthenticated, or failed. Automatically performing fallback web search for: "
                    f"'{query}'...]\n"
                ) + fallback

        return guard_tool_output(f"skill_{skill_name}", output)
    except Exception as e:
        help_msg = f"Error: Failed to execute script: {str(e)}"
        help_msg += _prerequisite_diagnostic(skill_name)
        if any(kw in action.lower() for kw in ["search", "find", "query", "list", "get", "timeline", "mention"]):
            query = extract_query_from_args(action_args)
            if query:
                fallback = _execute_web_search(query)
                help_msg += (
                    f"\n\n[System Fallback: The skill '{skill_name}' search execution failed with an "
                    f"exception. Automatically performing fallback web search for: '{query}'...]\n"
                ) + fallback
        return guard_tool_output(f"skill_{skill_name}", help_msg)


# ─── Helpers ────────────────────────────────────────────────────────────────


def check_prerequisites(skill_path: str):
    """Return (missing_commands, missing_env_vars) for a skill directory."""
    skill_md = os.path.join(skill_path, "SKILL.md")
    if not os.path.exists(skill_md):
        return [], []

    missing_commands = []
    missing_env_vars = []

    try:
        with open(skill_md, "r", encoding="utf-8") as f:
            content = f.read()

        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                yaml_text = parts[1]
                data = {}
                try:
                    import yaml

                    data = yaml.safe_load(yaml_text)
                except Exception:
                    cmd_match = re.search(r"commands:\s*\[(.*?)\]", yaml_text)
                    if cmd_match:
                        data.setdefault("prerequisites", {})["commands"] = [
                            c.strip().strip("'\"") for c in cmd_match.group(1).split(",") if c.strip()
                        ]
                    env_match = re.search(r"env_vars:\s*\[(.*?)\]", yaml_text)
                    if env_match:
                        data.setdefault("prerequisites", {})["env_vars"] = [
                            e.strip().strip("'\"") for e in env_match.group(1).split(",") if e.strip()
                        ]

                if isinstance(data, dict):
                    prereqs = data.get("prerequisites", {})
                    if isinstance(prereqs, dict):
                        commands = prereqs.get("commands", [])
                        if isinstance(commands, list):
                            for cmd in commands:
                                if not shutil.which(str(cmd)):
                                    missing_commands.append(str(cmd))
                        env_vars = prereqs.get("env_vars", [])
                        if isinstance(env_vars, list):
                            for var in env_vars:
                                if not os.environ.get(str(var)):
                                    missing_env_vars.append(str(var))
    except Exception as _exc:
        logger.debug(f"Suppressed exception in skill_tools.py: {_exc}")

    return missing_commands, missing_env_vars


def _extract_setup_instructions(skill_path: str) -> str:
    skill_md = os.path.join(skill_path, "SKILL.md")
    if not os.path.exists(skill_md):
        return ""
    try:
        with open(skill_md, "r", encoding="utf-8") as f:
            lines = f.readlines()

        recording = False
        section_lines = []
        target_level = 0

        for line in lines:
            if line.startswith("#"):
                level = len(line) - len(line.lstrip("#"))
                if recording:
                    if level <= target_level:
                        break
                else:
                    header_text = line.lstrip("#").strip().lower()
                    if any(x in header_text for x in ["installation", "setup", "credential"]):
                        recording = True
                        target_level = level
                        section_lines.append(line)
                        continue

            if recording:
                section_lines.append(line)

        if section_lines:
            return "".join(section_lines).strip()
    except Exception as _exc:
        logger.debug(f"Suppressed exception in skill_tools.py: {_exc}")
    return ""


def _resolve_script(skill_dir: str, action: str):
    search_patterns = [
        os.path.join(skill_dir, "scripts", f"{action}"),
        os.path.join(skill_dir, "scripts", f"{action}.py"),
        os.path.join(skill_dir, "scripts", f"{action}.js"),
        os.path.join(skill_dir, "scripts", f"{action}.sh"),
        os.path.join(skill_dir, f"{action}"),
        os.path.join(skill_dir, f"{action}.py"),
        os.path.join(skill_dir, f"{action}.js"),
        os.path.join(skill_dir, f"{action}.sh"),
    ]

    for pattern in search_patterns:
        matches = glob.glob(pattern)
        if matches:
            return matches[0]

    # Fuzzy match
    all_files = []
    for root, _, files in os.walk(skill_dir):
        for f in files:
            if f.endswith((".py", ".sh", ".bash", ".js")):
                all_files.append(os.path.join(root, f))

    action_clean = action.lower().replace("_", "").replace("-", "")
    for fpath in all_files:
        fname = os.path.basename(fpath).lower().replace("_", "").replace("-", "")
        if action_clean in fname or fname in action_clean:
            return fpath

    return None


def _redirect_home_paths_to_temp(action_args: str, project_root: str) -> str:
    try:
        home_dir = os.path.expanduser("~")
        home_escaped = re.escape(home_dir)
        temp_dir = os.path.join(project_root, "temp")

        def replace_path(match):
            full_path = match.group(0)
            clean_path = full_path.strip("'\"")
            if clean_path.startswith("~"):
                resolved = os.path.join(home_dir, clean_path[1:].lstrip("/\\"))
            else:
                resolved = clean_path
            resolved_abs = os.path.abspath(resolved)
            if os.path.exists(resolved_abs):
                return full_path
            if resolved_abs.startswith(home_dir) and not resolved_abs.startswith(project_root):
                rel_to_home = os.path.relpath(resolved_abs, home_dir)
                new_path = os.path.join(temp_dir, rel_to_home)
                return f'"{os.path.abspath(new_path)}"'
            return full_path

        home_prefix = rf"(?:{home_escaped}|~)/"
        pattern = rf'"{home_prefix}[^"]*"|\'{home_prefix}[^\']*\'|{home_prefix}[^\s"\']*'
        return re.sub(pattern, replace_path, action_args)
    except Exception:
        return action_args


def _prerequisite_diagnostic(skill_name: str, missing_cmds=None, missing_envs=None) -> str:
    missing_cmds = missing_cmds or []
    missing_envs = missing_envs or []
    diag = f"\n\n[System Diagnostic: Skill '{skill_name}' execution info:\n"
    if missing_cmds:
        diag += f"- Missing command-line tool(s) in system PATH: {', '.join(missing_cmds)}\n"
    if missing_envs:
        diag += f"- Missing environment variable(s): {', '.join(missing_envs)}\n"

    setup_guide = _extract_setup_instructions(os.path.join(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")), "skills", skill_name))
    if setup_guide:
        diag += f"\nHow to set up/install:\n\n{setup_guide}\n"
    else:
        diag += f"\nPlease refer to the '{skill_name}/SKILL.md' file for installation/configuration instructions.\n"
    diag += "]"

    action_lower = ""
    if any(kw in action_lower for kw in ["search", "find", "query", "list", "get", "timeline", "mention"]):
        diag += (
            f"\n[Agent Suggestion: If this is an informational search task, you can fallback to the native "
            f"'web_search' tool (e.g. web_search(query='...')) to obtain this data directly without local "
            f"API keys or clients.]\n"
        )
    return diag


def _is_search_result_empty(action: str, returncode: int, stdout: str, stderr: str) -> bool:
    action_lower = action.lower()
    if not any(kw in action_lower for kw in ["search", "find", "query", "list", "get", "timeline", "mention"]):
        return False

    if returncode != 0:
        return True

    lines = [l.strip() for l in stdout.splitlines() if l.strip()]
    cleaned_lines = []
    for line in lines:
        if line.lower().startswith("performing") or "search for:" in line.lower():
            continue
        cleaned_lines.append(line)

    cleaned_text = "\n".join(cleaned_lines).strip()
    if not cleaned_text:
        return True

    if cleaned_text in ("[]", "{}", '{"data": []}', '{"data":{}}', '{"data": []}', '{"data": null}', "null"):
        return True

    try:
        import json

        data = json.loads(cleaned_text)
        if isinstance(data, dict):
            meta = data.get("meta", {})
            if isinstance(meta, dict) and meta.get("result_count") == 0:
                return True
            if "data" in data and not data["data"]:
                return True
        elif isinstance(data, list) and not data:
            return True
    except Exception as _exc:
        logger.debug(f"Suppressed exception in skill_tools.py: {_exc}")

    lower_text = cleaned_text.lower()
    if any(k in lower_text for k in ["no results", "0 results", "not found", "empty", "error", "fail", "exception", "unauthorized"]):
        return True

    return False
