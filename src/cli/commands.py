"""Management subcommands for the Agent OS CLI.

These operate directly against the backend modules (no running server
required) so operators can inspect and mutate configuration from the terminal.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.memory.db import memory_db
from src.skills.manager import skill_manager


def _print_json(data) -> None:
    try:
        import json

        print(json.dumps(data, indent=2, ensure_ascii=False))
    except Exception:
        print(data)


# ---- Profiles ---------------------------------------------------------
def profiles_list() -> None:
    _print_json({"profiles": memory_db.get_profiles()})


def profiles_create(name: str, provider: str, model: str, soul: str = "", color: str = "#388bfd") -> None:
    if not __import__("re").match(r"^[a-zA-Z0-9_-]+$", name):
        print(f"error: invalid profile name '{name}' (letters, digits, - _ only)")
        return
    memory_db.create_profile(name=name, provider=provider, model=model, soul_content=soul, color=color)
    print(f"created profile '{name}'")


def profiles_activate(name: str) -> None:
    memory_db.set_active_profile(name)
    print(f"activated profile '{name}'")


def profiles_delete(name: str) -> None:
    if name == "default":
        print("error: cannot delete the default profile")
        return
    memory_db.delete_profile(name)
    print(f"deleted profile '{name}'")


# ---- Cron -------------------------------------------------------------
def cron_list() -> None:
    _print_json({"tasks": memory_db.get_all_cron_tasks()})


def cron_create(expression: str, title: str, description: str = "", deliver_to: str = "Local") -> None:
    task_id = memory_db.add_cron_task(
        cron_expression=expression,
        title=title,
        description=description,
        deliver_to=deliver_to,
    )
    print(f"created cron task #{task_id}: {title}")


def cron_delete(task_id: int) -> None:
    memory_db.delete_cron_task(task_id)
    print(f"deleted cron task #{task_id}")


def cron_runs(limit: int = 100) -> None:
    _print_json({"runs": memory_db.get_cron_runs(limit=limit)})


# ---- Skills -----------------------------------------------------------
def skills_list() -> None:
    _print_json({"installed": skill_manager.get_installed_skills()})


def skills_drafts() -> None:
    _print_json({"drafts": skill_manager.get_drafted_skills()})


def skills_create(name: str, content: str = "") -> None:
    result = skill_manager.draft_skill(name, content or f"# {name}\n\nDescribe this skill.")
    print(result)


def skills_delete(name: str) -> None:
    ok, msg = skill_manager.delete_skill(name)
    print(f"{'ok' if ok else 'error'}: {msg}")


# ---- Memory -----------------------------------------------------------
def memory_list(target: str) -> None:
    if target not in ("memory", "user"):
        print("error: target must be 'memory' or 'user'")
        return
    _print_json(memory_db.get_user_profile(target))


def memory_add(target: str, key: str, value: str) -> None:
    memory_db.set_user_profile(target, key, value)
    print(f"set {target}.{key}")


# ---- Setup / Logs -----------------------------------------------------
def setup() -> None:
    from src.setup import run_setup

    run_setup()


def logs(tail: int = 100, component: str = "backend", follow: bool = False) -> None:
    import time
    from src.cli import service

    if component == "backend":
        log_file = service.backend_log_file()
    elif component == "web":
        log_file = service.web_log_file()
    elif component == "searxng":
        log_file = service.searxng_log_file()
    else:
        print(f"error: unknown component '{component}'")
        return

    if not log_file.exists():
        print(f"no log file at {log_file}")
        return

    try:
        with open(log_file, "r", errors="replace") as f:
            lines = f.readlines()
            for line in lines[-tail:]:
                print(line.rstrip("\n"))

            if follow:
                print(f"\n--- Following {component} logs ({log_file}) | Press Ctrl-C to stop ---")
                while True:
                    line = f.readline()
                    if line:
                        print(line.rstrip("\n"), flush=True)
                    else:
                        time.sleep(0.3)
    except KeyboardInterrupt:
        print("\n[Logs stopped]")





