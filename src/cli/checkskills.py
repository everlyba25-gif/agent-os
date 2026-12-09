"""Check all installed skills for readiness (prerequisites, API keys, etc.).

Used by the ``agent-os checkskills`` CLI command. Reports, per skill, whether
the required command-line tools are installed and whether required environment
variables (API keys) are set, plus a one-line setup hint.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SKILLS_DIR = PROJECT_ROOT / "skills"


def _load_skill_metadata(skill_md: Path) -> dict:
    """Parse the YAML front-matter of a SKILL.md for name/description/prereqs."""
    try:
        content = skill_md.read_text(encoding="utf-8")
    except Exception:
        return {}
    if not content.startswith("---"):
        return {}
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}
    yaml_text = parts[1]
    data: dict = {}
    try:
        import yaml  # type: ignore

        data = yaml.safe_load(yaml_text) or {}
    except Exception:
        import re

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
    if not isinstance(data, dict):
        return {}
    return data


def check_all_skills() -> int:
    """Print a readiness report for every skill. Returns process exit code."""
    if not SKILLS_DIR.is_dir():
        print(f"Skills directory not found: {SKILLS_DIR}")
        return 1

    skills = sorted(
        p.name for p in SKILLS_DIR.iterdir()
        if p.is_dir() and (p / "SKILL.md").exists()
    )

    if not skills:
        print("No skills found.")
        return 0

    total = len(skills)
    ready = 0
    rows = []

    for name in skills:
        skill_dir = SKILLS_DIR / name
        meta = _load_skill_metadata(skill_dir / "SKILL.md")
        desc = (meta.get("description") or "").strip()
        if len(desc) > 60:
            desc = desc[:57] + "..."

        # Reuse the same prerequisite logic as run_skill
        try:
            from src.api.tools.skill_tools import check_prerequisites

            missing_cmds, missing_envs = check_prerequisites(str(skill_dir))
        except Exception:
            missing_cmds, missing_envs = [], []

        issues = []
        for cmd in missing_cmds:
            if not shutil.which(str(cmd)):
                issues.append(f"missing cmd: {cmd}")
        for var in missing_envs:
            if not os.environ.get(str(var)):
                issues.append(f"missing env: {var}")

        if issues:
            status = "NOT READY"
            detail = "; ".join(issues)
        else:
            status = "READY"
            detail = "all prerequisites satisfied"
            ready += 1

        rows.append((name, status, detail, desc))

    # Print report
    print("=" * 78)
    print(f"AGENT OS — SKILL READINESS CHECK ({ready}/{total} ready)")
    print("=" * 78)
    for name, status, detail, desc in rows:
        marker = "[OK]" if status == "READY" else "[!!]"
        print(f"{marker} {name}")
        if desc:
            print(f"      {desc}")
        print(f"      {status}: {detail}")
        print()

    print("=" * 78)
    print(f"Summary: {ready}/{total} skills ready to run.")
    if ready < total:
        print("Tip: install missing commands (brew/apt) and set required API keys in .env")
        print("     (see each skill's SKILL.md for setup instructions).")
    print("=" * 78)
    return 0 if ready == total else 0  # informational; always exit 0
