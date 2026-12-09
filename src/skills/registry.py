"""
Dynamic Skill and Plugin Registry Engine with Hot-Reloading Support.
Provides:
  - Discovery of filesystem skills and plugins
  - Hot-reloading of agent tool definitions without restarting the server
  - Plugin metadata catalog
"""

import os
import re
import logging
from typing import List, Dict, Any

from src.skills.manager import skill_manager

logger = logging.getLogger(__name__)


def discover_skills_on_disk(directories: List[str] = None) -> List[Dict[str, Any]]:
    """Discovers all skills defined with SKILL.md across designated directories."""
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    search_dirs = directories or [
        os.path.join(project_root, "skills"),
        os.path.join(project_root, "skills_drafts")
    ]

    discovered = []
    for base_dir in search_dirs:
        if not os.path.exists(base_dir):
            continue

        for entry in os.listdir(base_dir):
            folder_path = os.path.join(base_dir, entry)
            if not os.path.isdir(folder_path):
                continue

            skill_md_path = os.path.join(folder_path, "SKILL.md")
            if os.path.exists(skill_md_path):
                metadata = parse_skill_markdown(skill_md_path, folder_name=entry)
                metadata["path"] = folder_path
                metadata["source_dir"] = os.path.basename(base_dir)
                discovered.append(metadata)

    return discovered


def parse_skill_markdown(file_path: str, folder_name: str) -> Dict[str, Any]:
    """Parses name, description, and tags from SKILL.md."""
    name = folder_name
    description = ""
    tags = []

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Parse YAML frontmatter if present
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                frontmatter = parts[1]
                for line in frontmatter.splitlines():
                    if line.startswith("name:"):
                        name = line.split("name:", 1)[1].strip().strip('"\'')
                    elif line.startswith("description:"):
                        description = line.split("description:", 1)[1].strip().strip('"\'')
                    elif line.startswith("tags:"):
                        tags = [t.strip() for t in line.split("tags:", 1)[1].split(",") if t.strip()]

        if not description:
            # Fallback: Extract first heading or line
            first_lines = [l.strip() for l in content.splitlines() if l.strip() and not l.startswith("#")]
            if first_lines:
                description = first_lines[0][:150]
    except Exception as e:
        logger.warning(f"Error parsing {file_path}: {e}")

    return {
        "name": name,
        "description": description or f"Skill {folder_name}",
        "tags": tags,
        "folder_name": folder_name
    }


def reload_skills_and_clear_cache() -> Dict[str, Any]:
    """Hot-reloads skills from disk and invalidates the cached tool definitions."""
    skills = discover_skills_on_disk()

    # Clear cached tool definitions in tools/__init__.py
    try:
        import src.api.tools as tools_pkg
        tools_pkg._tool_definitions_cache = None
    except Exception as e:
        logger.warning(f"Could not clear tool cache: {e}")

    return {
        "status": "success",
        "reloaded_count": len(skills),
        "skills": skills
    }


def list_plugins_catalog() -> List[Dict[str, Any]]:
    """Returns the catalog of all available local plugins and extensions."""
    skills = discover_skills_on_disk()
    return [
        {
            "id": s["folder_name"],
            "name": s["name"],
            "description": s["description"],
            "type": "skill_extension",
            "source": s.get("source_dir", "skills"),
            "status": "active"
        }
        for s in skills
    ]
