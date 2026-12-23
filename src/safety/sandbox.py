"""
Sandbox & Execution Safety Module
Provides hardened subprocess execution, resource limiting, timeout controls,
and safety inspection against dangerous shell commands and destructive file operations.
"""

import os
import sys
import shlex
import signal
import subprocess
import tempfile
import re
import logging
from typing import Optional, Tuple, Dict, Any, List

logger = logging.getLogger(__name__)

# Allowlisted binaries permitted in strict shell=False sandbox execution
ALLOWED_SANDBOX_BINARIES = frozenset({
    "python", "python3", "pytest", "uv", "ruff", "flake8",
    "git", "ls", "cat", "head", "tail", "grep", "rg", "find",
    "wc", "sort", "uniq", "echo", "pwd", "mkdir", "touch",
    "cp", "mv", "sleep", "node", "npm", "npx", "tsc", "sqlite3", "env",
})

_SHELL_CHAIN_OR_REDIRECT_RE = re.compile(r"[;&|`<>]|\$\(")

# Destructive & Dangerous Command Patterns
BLOCKED_SHELL_PATTERNS = [
    r"rm\s+-(?:r|f|rf|fr)\s+/(?:\s|$)",        # rm -rf /
    r"rm\s+-(?:r|f|rf|fr)\s+/\*",             # rm -rf /*
    r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:", # Fork bomb
    r"mkfs(?:\.[a-z0-9]+)?\s+",               # mkfs formatting
    r"dd\s+if=/dev/(?:zero|urandom|random)\s+of=/dev/", # Disk overwrite
    r">\s*/dev/sd[a-z]",                       # Direct disk overwrite
    r"chmod\s+-[rR]\s+777\s+/",                # Chmod root
    r"chown\s+-[rR]\s+.*\s+/",                # Chown root
    r"curl.*\|\s*(?:bash|sh|zsh)",             # Remote script pipe to shell
    r"wget.*\|\s*(?:bash|sh|zsh)",             # Remote script pipe to shell
    r"(?:cat|head|tail|less|more|vi|vim|nano)\s+.*(?:\.env|\.encryption_key|id_rsa|id_ed25519)", # Secret file inspection
    r"(?:^|[;&|])\s*(?:sudo|doas|su)(?:\s+|$)",          # Privilege escalation
    r"(?:^|[;&|])\s*(?:reboot|shutdown|poweroff|init\s+[06])(?:\s+|$)", # Host reboot/shutdown
]

DANGEROUS_PYTHON_PATTERNS = [
    r"os\s*\.\s*(?:remove|unlink|rmdir)\s*\(",
    r"shutil\s*\.\s*rmtree\s*\(",
    r"subprocess\s*\.\s*(?:Popen|run|call)\s*\(\s*\[?\s*['\"]rm['\"]",
    r"os\s*\.\s*system\s*\(\s*['\"].*rm\s+",
]


def is_dangerous(code: str) -> bool:
    """
    Scans code/command for destructive actions, ANSI escape bypasses, and unauthorized system access.
    """
    if not code or not isinstance(code, str):
        return False

    # 1. Check for ANSI escape sequences (Terminal injection)
    if r"\x1b" in code or r"\033" in code or "\x1b" in code or "\033" in code:
        return True

    # 2. Check blocked shell patterns
    for pattern in BLOCKED_SHELL_PATTERNS:
        if re.search(pattern, code, re.IGNORECASE):
            return True

    # 3. Check dangerous python patterns
    for pattern in DANGEROUS_PYTHON_PATTERNS:
        if re.search(pattern, code, re.IGNORECASE):
            return True

    return False


def validate_safe_command(command: str) -> Tuple[bool, str]:
    """
    Validates a command before execution.
    Returns (is_allowed, reason_if_blocked).
    """
    if is_dangerous(command):
        return False, "BLOCKED: Command contains potentially destructive or unauthorized system operations."
    
    # Check prohibited package managers (Agent-OS skills should use run_skill)
    lowered = command.lower()
    if any(pkg_cmd in lowered for pkg_cmd in ["pip install", "pip3 install", "python -m pip install", "uv pip install", "npm install -g"]):
        return False, "PROHIBITED: Package installation via terminal is disabled. Use pre-installed skills via 'run_skill'."

    return True, ""


def parse_and_validate_allowlisted_command(
    command: str,
    allow_shell_operators: bool = False,
) -> Tuple[bool, List[str], str]:
    """
    Validates a command against safety rules and an explicit binary allowlist,
    returning parsed argv tokens for shell=False execution.
    """
    allowed, reason = validate_safe_command(command)
    if not allowed:
        return False, [], reason

    if not command or not command.strip():
        return False, [], "BLOCKED: Empty command."

    if not allow_shell_operators:
        try:
            lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|<>")
            lexer.whitespace_split = False
            raw_tokens = list(lexer)
        except ValueError as parse_err:
            return False, [], f"BLOCKED: Malformed command syntax: {parse_err}"

        for tok in raw_tokens:
            if tok and all(ch in ";&|<>" for ch in tok):
                return (
                    False,
                    [],
                    "BLOCKED: Shell chaining, subshell, or redirection operators are not permitted in allowlist sandbox mode.",
                )
        # Also block unquoted subshell expansion $( or backticks outside single quotes
        stripped_sq = re.sub(r"'[^']*'", "", command)
        if "`" in stripped_sq or "$(" in stripped_sq:
            return (
                False,
                [],
                "BLOCKED: Subshell command substitution is not permitted in allowlist sandbox mode.",
            )

    try:
        tokens = shlex.split(command)
    except ValueError as parse_err:
        return False, [], f"BLOCKED: Malformed command syntax: {parse_err}"

    if not tokens:
        return False, [], "BLOCKED: Empty command."

    binary = os.path.basename(tokens[0])
    extra_bins = {
        b.strip()
        for b in os.getenv("SANDBOX_EXTRA_BINARIES", "").split(",")
        if b.strip()
    }
    if binary not in ALLOWED_SANDBOX_BINARIES and binary not in extra_bins:
        return (
            False,
            [],
            f"BLOCKED: Binary '{binary}' is not in the sandbox allowlist.",
        )

    return True, tokens, ""


def set_process_resource_limits():
    """
    Sets POSIX resource limits on subprocess (CPU time, address space limit).
    Called in preexec_fn on Unix systems.
    """
    try:
        import resource
        # Limit CPU time to 60 seconds of computation
        resource.setrlimit(resource.RLIMIT_CPU, (60, 65))
        # Limit address space to 2GB memory if possible
        try:
            max_memory = 2 * 1024 * 1024 * 1024  # 2GB
            resource.setrlimit(resource.RLIMIT_AS, (max_memory, max_memory))
        except (ValueError, resource.error):
            pass
    except ImportError:
        pass


def _preexec_with_limits():
    """Sets new session process group and POSIX resource limits on subprocess."""
    try:
        os.setsid()
    except Exception as _exc:
        logger.debug(f"Suppressed exception in sandbox.py: {_exc}")
    set_process_resource_limits()


SAFE_ENV_ALLOWLIST = (
    "PATH",
    "HOME",
    "USER",
    "LOGNAME",
    "SHELL",
    "LANG",
    "LC_ALL",
    "LC_CTYPE",
    "TERM",
    "TMPDIR",
    "TEMP",
    "TMP",
    "TZ",
    "SYSTEMROOT",
    "COMSPEC",
)

_SENSITIVE_ENV_MARKERS = ("KEY", "SECRET", "TOKEN", "PASSWORD", "CREDENTIAL", "AUTH", "OPENAI_API_KEY", "LLM_API_KEY", "ANTHROPIC_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_API_KEY")


def _build_sanitized_env(
    project_root: str,
    extra_env: Optional[Dict[str, str]] = None,
) -> Dict[str, str]:
    """Build a minimal subprocess environment without leaking host secrets."""
    exec_env: Dict[str, str] = {}
    for key in SAFE_ENV_ALLOWLIST:
        val = os.environ.get(key)
        if val is not None:
            exec_env[key] = val

    if extra_env:
        for k, v in extra_env.items():
            upper_k = k.upper()
            if any(marker in upper_k for marker in _SENSITIVE_ENV_MARKERS):
                continue
            exec_env[k] = v

    venv_bin = os.path.join(project_root, "venv", "bin")
    if os.path.exists(venv_bin):
        current_path = exec_env.get("PATH", "")
        exec_env["PATH"] = f"{venv_bin}:{current_path}" if current_path else venv_bin

    exec_env["PYTHONDONTWRITEBYTECODE"] = "1"
    exec_env["PYTHONIOENCODING"] = "utf-8"
    return exec_env


def safe_terminal_execute(
    command: str,
    cwd: Optional[str] = None,
    timeout: int = 30,
    env: Optional[Dict[str, str]] = None,
    allow_write: bool = True,
    strict_allowlist: Optional[bool] = None,
) -> str:
    """
    Executes a command safely inside a controlled subprocess with strict timeout,
    process group isolation, and resource bounding.
    Defaults to shell=False with binary allowlist when strict_allowlist is enabled.
    """
    use_strict = (
        strict_allowlist
        if strict_allowlist is not None
        else os.getenv("AGENT_OS_SANDBOX_STRICT", "true").strip().lower() in ("true", "1", "yes")
    )

    if use_strict:
        allowed, tokens, reason = parse_and_validate_allowlisted_command(command)
        if not allowed:
            return f"Execution Error: {reason}"
        popen_target: Any = tokens
        use_shell = False
    else:
        allowed, reason = validate_safe_command(command)
        if not allowed:
            return f"Execution Error: {reason}"
        popen_target = command
        use_shell = True

    # 2. Prepare CWD and Environment
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    exec_cwd = cwd or os.getenv("TERMINAL_CWD", os.getcwd())
    if not os.path.exists(exec_cwd):
        try:
            os.makedirs(exec_cwd, exist_ok=True)
        except Exception:
            exec_cwd = project_root

    exec_env = _build_sanitized_env(project_root=project_root, extra_env=env)

    preexec = None
    if sys.platform != "win32":
        preexec = _preexec_with_limits

    proc = None
    try:
        proc = subprocess.Popen(
            popen_target,
            shell=use_shell,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=exec_cwd,
            env=exec_env,
            preexec_fn=preexec,
        )

        stdout, stderr = proc.communicate(timeout=timeout)
        output = ""
        if stdout:
            output += f"STDOUT:\n{stdout}\n"
        if stderr:
            output += f"STDERR:\n{stderr}\n"
        output += f"Exit Code: {proc.returncode}"
        try:
            from src.agents.tool_result_guard import guard_tool_output
            output = guard_tool_output("terminal", output)
        except Exception as _exc:
            logger.debug(f"Suppressed exception in sandbox.py: {_exc}")
        return output

    except subprocess.TimeoutExpired:
        if proc:
            try:
                if sys.platform != "win32":
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                else:
                    proc.kill()
            except Exception as e:
                logger.warning(f"Error terminating timed out process: {e}")
        return f"Error: Command execution timed out after {timeout} seconds."

    except Exception as e:
        return f"Failed to execute command: {str(e)}"


def sandbox_execute_python(code: str, force_run: bool = False, timeout: int = 15) -> str:
    """
    Executes Python code in a local isolated subprocess with timeout and safety checks.
    """
    if not force_run and is_dangerous(code):
        return (
            "SMART APPROVAL REQUIRED: The code contains potentially destructive operations. "
            "Please ask the user to explicitly approve or provide 'force_run=True'."
        )

    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(code)
        temp_path = f.name

    try:
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        python_bin = os.path.join(project_root, "venv", "bin", "python3")
        if not os.path.exists(python_bin):
            python_bin = sys.executable

        result = subprocess.run(
            [python_bin, temp_path],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            cwd=project_root,
            env=_build_sanitized_env(project_root=project_root),
        )
        output = result.stdout
        if result.stderr:
            output += f"\nErrors:\n{result.stderr}"
        try:
            from src.agents.tool_result_guard import guard_tool_output
            output = guard_tool_output("sandbox_execute_python", output)
        except Exception as _exc:
            logger.debug(f"Suppressed exception in sandbox.py: {_exc}")
        return output
    except subprocess.TimeoutExpired:
        return f"Execution Error: Code timed out after {timeout} seconds."
    except Exception as e:
        return f"Execution Error: {str(e)}"
    finally:
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception as _exc:
                logger.debug(f"Suppressed exception in sandbox.py: {_exc}")
