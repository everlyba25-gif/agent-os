import json
import os
import re
import shutil
import zipfile
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Union

import yaml

from src.safety.checkpoint import create_checkpoint

SKILLS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "skills")
DRAFTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "skills_drafts")

os.makedirs(SKILLS_DIR, exist_ok=True)
os.makedirs(DRAFTS_DIR, exist_ok=True)

_SKILL_STOPWORDS = frozenset({
    "documents", "document", "file", "files", "data", "text", "info", "information",
    "pdf", "docx", "txt", "search", "find", "get", "read", "write", "process", "script",
    "code", "page", "pages", "line", "lines", "system", "tool", "skill", "agent", "user",
})

_DANGEROUS_SKILL_PATTERNS = (
    r"curl\s+.*\|\s*(bash|sh|zsh)",
    r"wget\s+.*\|\s*(bash|sh|zsh)",
    r"nc\s+-e",
    r"/dev/tcp/",
    r"rm\s+-rf\s+/",
    r"base64\s+-d\s*\|\s*(bash|sh|zsh)",
    r"eval\s*\(",
)


class SkillUsageTracker:
    def __init__(self, skills_dir: str):
        self.skills_dir = skills_dir
        self.usage_file = os.path.join(skills_dir, ".usage.json")

    def load(self) -> dict:
        if not os.path.exists(self.usage_file):
            return {}
        try:
            with open(self.usage_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def save(self, data: dict) -> None:
        try:
            with open(self.usage_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def get_record(self, skill_name: str) -> dict:
        data = self.load()
        if skill_name not in data:
            data[skill_name] = {
                "use_count": 0,
                "last_used_at": None,
                "created_at": datetime.utcnow().isoformat(),
                "state": "active",
            }
            self.save(data)
        return data[skill_name]

    def update_state(self, skill_name: str, state: str) -> None:
        data = self.load()
        if skill_name not in data:
            self.get_record(skill_name)
            data = self.load()
        data[skill_name]["state"] = state
        self.save(data)

    def bump_use(self, skill_name: str) -> None:
        data = self.load()
        if skill_name not in data:
            self.get_record(skill_name)
            data = self.load()
        data[skill_name]["use_count"] = data[skill_name].get("use_count", 0) + 1
        data[skill_name]["last_used_at"] = datetime.utcnow().isoformat()
        self.save(data)

    def delete_record(self, skill_name: str) -> None:
        data = self.load()
        if skill_name in data:
            del data[skill_name]
            self.save(data)


class SkillManager:
    def __init__(self):
        self.tracker = SkillUsageTracker(SKILLS_DIR)
        self._skills_cache = None
        self._skills_cache_sig = None

    @staticmethod
    def is_valid_skill_name(name: str) -> bool:
        """Validate skill name against regex ^[a-z][a-z0-9_-]*$"""
        return bool(name and re.match(r"^[a-z][a-z0-9_-]*$", name))

    @staticmethod
    def extract_frontmatter(content: str):
        """Extracts YAML frontmatter from a markdown string."""
        if len(content) > 200000:
            return {}, "Error: SKILL.md is too large (exceeds 200,000 characters)."

        match = re.search(r"^---\s*\n(.*?)\n---\s*\n(.*)$", content, re.DOTALL)
        if match:
            try:
                return yaml.safe_load(match.group(1)), match.group(2)
            except yaml.YAMLError:
                return {}, content
        return {}, content

    def validate_skill_metadata(self, meta: dict, folder_name: str) -> Tuple[bool, str]:
        """Validates that a skill has required fields and a valid name."""
        if not meta:
            return False, "No valid YAML frontmatter found in SKILL.md."
        name = meta.get("name")
        if not name:
            return False, "Missing required field 'name' in frontmatter."
        if not self.is_valid_skill_name(name):
            return False, f"Invalid skill name '{name}'. Must match ^[a-z][a-z0-9_-]*$"
        if not meta.get("description"):
            return False, "Missing required field 'description' in frontmatter."
        return True, ""

    def scan_skill_security(self, content: str) -> Tuple[bool, str]:
        """Scans skill markdown for malicious patterns. Returns (is_safe, reason)."""
        content_lower = content.lower()
        for pattern in _DANGEROUS_SKILL_PATTERNS:
            if re.search(pattern, content_lower):
                return False, f"Security Scanner: Malicious pattern '{pattern}' detected."
        return True, ""

    def _build_skills_cache(self) -> List[Dict]:
        skills_list: List[Dict] = []
        usage_data = self.tracker.load()

        for item in os.listdir(SKILLS_DIR):
            if item.startswith("."):
                continue
            path = os.path.join(SKILLS_DIR, item)
            if usage_data.get(item.replace(".md", ""), {}).get("state") == "disabled":
                continue

            name = None
            desc = "No description available."
            tags: List[str] = []
            is_dir = False

            if os.path.isfile(path) and item.endswith(".md"):
                with open(path, "r", encoding="utf-8") as f:
                    meta, _ = self.extract_frontmatter(f.read())
                if meta:
                    name = meta.get("name", item.replace(".md", ""))
                    desc = meta.get("description", desc)
                    tags = meta.get("metadata", {}).get("agent_os", {}).get("tags", [])
            elif os.path.isdir(path):
                skill_md = os.path.join(path, "SKILL.md")
                if os.path.exists(skill_md):
                    is_dir = True
                    with open(skill_md, "r", encoding="utf-8") as f:
                        meta, _ = self.extract_frontmatter(f.read())
                    if meta:
                        name = meta.get("name", item)
                        desc = meta.get("description", desc)
                        tags = meta.get("metadata", {}).get("agent_os", {}).get("tags", [])

            actions: List[str] = []
            if is_dir:
                scripts_path = os.path.join(path, "scripts")
                if os.path.isdir(scripts_path):
                    actions = [
                        f for f in os.listdir(scripts_path)
                        if os.path.isfile(os.path.join(scripts_path, f)) and not f.startswith(".")
                    ]

            if name:
                skills_list.append({
                    "name": name,
                    "description": desc,
                    "tags": tags,
                    "is_dir": is_dir,
                    "path": path,
                    "actions": actions,
                })
        return skills_list

    @staticmethod
    def _compute_skills_signature(skills_dir: str = SKILLS_DIR) -> tuple:
        """Lightweight filesystem signature to detect added, removed, or edited skills."""
        entries: List[Tuple[str, int]] = []
        try:
            usage_path = os.path.join(skills_dir, ".usage.json")
            usage_mtime = os.stat(usage_path).st_mtime_ns if os.path.exists(usage_path) else 0
            entries.append((".usage.json", usage_mtime))

            for item in sorted(os.listdir(skills_dir)):
                if item.startswith("."):
                    continue
                path = os.path.join(skills_dir, item)
                if os.path.isfile(path) and item.endswith(".md"):
                    entries.append((item, os.stat(path).st_mtime_ns))
                elif os.path.isdir(path):
                    skill_md = os.path.join(path, "SKILL.md")
                    if os.path.exists(skill_md):
                        entries.append((item, os.stat(skill_md).st_mtime_ns))
        except OSError:
            return ()
        return tuple(entries)

    @staticmethod
    def _normalize_text(text: str) -> str:
        return re.sub(r"[-_\s]+", " ", text.lower()).strip()

    @classmethod
    def _score_skill_match(
        cls,
        skill: Dict,
        query_lower: str,
        query_words: set,
        laya_matched_names: set,
        query_normalized: str = "",
    ) -> int:
        score = 0
        if skill["name"] in laya_matched_names:
            score += 50
        if not query_lower:
            return score

        norm_query = query_normalized or cls._normalize_text(query_lower)
        name_lower = skill["name"].lower()
        name_spaced = cls._normalize_text(name_lower)
        desc_lower = skill["description"].lower()

        if (
            re.search(r"\b" + re.escape(name_lower) + r"\b", query_lower)
            or (name_spaced and re.search(r"\b" + re.escape(name_spaced) + r"\b", norm_query))
        ):
            score += 100

        for tag in skill.get("tags", []):
            tag_lower = tag.lower().strip()
            if tag_lower and tag_lower not in _SKILL_STOPWORDS:
                tag_spaced = cls._normalize_text(tag_lower)
                if (
                    re.search(r"\b" + re.escape(tag_lower) + r"\b", query_lower)
                    or (tag_spaced and re.search(r"\b" + re.escape(tag_spaced) + r"\b", norm_query))
                ):
                    score += 20

        for qw in query_words:
            pat = r"\b" + re.escape(qw) + r"\b"
            if re.search(pat, name_spaced) or re.search(pat, name_lower):
                score += 10
            elif re.search(pat, desc_lower):
                score += 2

        return score

    @classmethod
    def _skill_matches_query(
        cls,
        skill: Dict,
        query_lower: str,
        query_words: set,
        laya_matched_names: set,
    ) -> bool:
        return cls._score_skill_match(skill, query_lower, query_words, laya_matched_names) > 0

    def _ensure_skills_cache_fresh(self) -> List[Dict]:
        sig = self._compute_skills_signature(SKILLS_DIR)
        if getattr(self, "_skills_cache", None) is None or sig != getattr(self, "_skills_cache_sig", None):
            self._skills_cache = self._build_skills_cache()
            self._skills_cache_sig = sig
        return self._skills_cache

    def matches_installed_skill_name(self, query: str) -> Optional[str]:
        """Return the matched installed skill name if the query explicitly invokes or names one."""
        if not query or not query.strip():
            return None

        skills = self._ensure_skills_cache_fresh()
        query_lower = query.lower()
        norm_query = self._normalize_text(query_lower)
        invoke_prefix = r"(?:dùng|sử dụng|bằng|chạy|gọi|use|using|with|run|call|invoke|skill|kỹ năng)\s+(?:the\s+)?"

        for s in skills:
            raw_name = str(s.get("name", "")).strip()
            if not raw_name:
                continue
            name_lower = raw_name.lower()
            name_spaced = self._normalize_text(name_lower)
            if not name_spaced:
                continue

            # Multi-word / hyphenated / underscored skills match cleanly anywhere on word boundaries.
            if " " in name_spaced:
                if (
                    re.search(r"\b" + re.escape(name_lower) + r"\b", query_lower)
                    or re.search(r"\b" + re.escape(name_spaced) + r"\b", norm_query)
                ):
                    return raw_name
            else:
                # Single-word skills (e.g. "plan", "pdf", "excalidraw") require an invocation cue
                # to avoid false positives in ordinary prose.
                if re.search(invoke_prefix + re.escape(name_lower) + r"\b", query_lower):
                    return raw_name

        return None

    def get_level_0_summary(self, query: str = None) -> str:
        """Returns a ranked summary of installed active skills relevant to the query."""
        skills_cache = self._ensure_skills_cache_fresh()

        laya_matched_names: set = set()
        if query:
            try:
                from src.skills.laya_skill_matcher import get_laya_skill_matcher

                laya_res = get_laya_skill_matcher().match_skills(query, self._skills_cache)
                laya_matched_names.update(laya_res.get("matched_skills", []))
            except Exception:
                pass

        query_lower = query.lower() if query else ""
        query_normalized = self._normalize_text(query_lower) if query_lower else ""
        query_words = (
            {w for w in re.findall(r"\w+", query_lower) if len(w) >= 3 and w not in _SKILL_STOPWORDS}
            if query_lower
            else set()
        )

        scored_matches: List[Tuple[int, str, str]] = []
        for s in skills_cache:
            score = self._score_skill_match(
                s,
                query_lower,
                query_words,
                laya_matched_names,
                query_normalized=query_normalized,
            )
            if score > 0:
                actions_str = f" [Actions/Scripts: {', '.join(s['actions'])}]" if s.get("actions") else ""
                loc_str = f"\n  (Location: {s['path']})" if s.get("path") else ""
                summary_line = f"- **{s['name']}**: {s['description']}{actions_str}{loc_str}"
                scored_matches.append((score, s["name"].lower(), summary_line))

        if not scored_matches:
            return ""
        scored_matches.sort(key=lambda item: (-item[0], item[1]))
        matched_summaries = [item[2] for item in scored_matches[:5]]
        return "Matched Skills (relevant to your current task; read playbooks with read_skill if needed):\n" + "\n".join(
            matched_summaries
        )

    def get_structured_skills(self, directory: str) -> List[Dict]:
        """Returns a list of dictionaries containing skill metadata and content."""
        skills = []
        if not os.path.exists(directory):
            return skills
        for item in os.listdir(directory):
            if item.startswith("."):
                continue
            path = os.path.join(directory, item)
            skill_id = item.replace(".md", "")
            record = self.tracker.get_record(skill_id) if directory == SKILLS_DIR else {}

            if os.path.isfile(path) and item.endswith(".md"):
                with open(path, "r", encoding="utf-8") as f:
                    meta, content = self.extract_frontmatter(f.read())
                skills.append({
                    "id": skill_id,
                    "name": meta.get("name", item),
                    "description": meta.get("description", "No description available."),
                    "type": "file",
                    "content": content,
                    "usage": record,
                })
            elif os.path.isdir(path):
                skill_md = os.path.join(path, "SKILL.md")
                if os.path.exists(skill_md):
                    with open(skill_md, "r", encoding="utf-8") as f:
                        meta, content = self.extract_frontmatter(f.read())
                    skills.append({
                        "id": item,
                        "name": meta.get("name", item),
                        "description": meta.get("description", "No description available."),
                        "type": "directory",
                        "content": content,
                        "usage": record,
                    })
        return skills

    def get_installed_skills(self) -> List[Dict]:
        return self.get_structured_skills(SKILLS_DIR)

    def get_drafted_skills(self) -> List[Dict]:
        return self.get_structured_skills(DRAFTS_DIR)

    def _read_and_format_skill_file(self, target_path: str, skill_name: str, project_root: str) -> str:
        self.tracker.bump_use(skill_name)
        with open(target_path, "r", encoding="utf-8") as f:
            return f.read().replace("{baseDir}", project_root).replace("skills/skills/", "skills/")

    def read_skill(self, skill_name: str, file_path: str = None) -> str:
        """Reads the full content of a skill and bumps usage counter."""
        project_root = os.path.abspath(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        if file_path:
            dir_path = os.path.join(SKILLS_DIR, skill_name)
            if not os.path.isdir(dir_path):
                return f"Error: Skill '{skill_name}' is not a directory, cannot read '{file_path}'."
            target_path = os.path.abspath(os.path.join(dir_path, file_path))
            if target_path.startswith(os.path.abspath(dir_path)) and os.path.exists(target_path):
                return self._read_and_format_skill_file(target_path, skill_name, project_root)
            return f"Error: File '{file_path}' not found in skill '{skill_name}' or path is invalid."

        file_path_direct = os.path.join(SKILLS_DIR, f"{skill_name}.md")
        if os.path.exists(file_path_direct):
            return self._read_and_format_skill_file(file_path_direct, skill_name, project_root)

        skill_md = os.path.join(SKILLS_DIR, skill_name, "SKILL.md")
        if os.path.isdir(os.path.join(SKILLS_DIR, skill_name)) and os.path.exists(skill_md):
            return self._read_and_format_skill_file(skill_md, skill_name, project_root)

        return f"Error: Skill '{skill_name}' not found."

    def draft_skill(self, skill_name: str, content: str) -> str:
        """Saves a skill to the drafts directory for user confirmation."""
        draft_path = os.path.join(DRAFTS_DIR, f"{skill_name}.md")
        with open(draft_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Skill '{skill_name}' drafted successfully at {draft_path}. Waiting for user confirmation to deploy."

    def deploy_draft(self, skill_name: str) -> Tuple[bool, str]:
        """Moves a drafted skill to the main skills directory."""
        draft_path = os.path.join(DRAFTS_DIR, f"{skill_name}.md")
        dest_path = os.path.join(SKILLS_DIR, f"{skill_name}.md")
        if not os.path.exists(draft_path):
            return False, "Draft not found."

        with open(draft_path, "r", encoding="utf-8") as f:
            meta, _ = self.extract_frontmatter(f.read())
        valid, err = self.validate_skill_metadata(meta, skill_name)
        if not valid:
            return False, err

        shutil.move(draft_path, dest_path)
        self.tracker.get_record(skill_name)
        self._skills_cache = None
        return True, "Skill deployed successfully."

    def delete_skill(self, skill_name: str) -> Tuple[bool, str]:
        """Deletes an installed skill (file or folder)."""
        file_path = os.path.join(SKILLS_DIR, f"{skill_name}.md")
        dir_path = os.path.join(SKILLS_DIR, skill_name)

        if os.path.exists(file_path):
            os.remove(file_path)
            self.tracker.delete_record(skill_name)
            self._skills_cache = None
            return True, f"Skill file '{skill_name}.md' deleted successfully."
        if os.path.exists(dir_path):
            shutil.rmtree(dir_path)
            self.tracker.delete_record(skill_name)
            self._skills_cache = None
            return True, f"Skill folder '{skill_name}' deleted successfully."
        return False, f"Skill '{skill_name}' not found."

    def toggle_skill_state(self, skill_name: str, state: str) -> Tuple[bool, str]:
        self.tracker.update_state(skill_name, state)
        self._skills_cache = None
        return True, f"Skill '{skill_name}' is now {state}."

    def _validate_skill_dir(self, skill_dir: str, base_name: str) -> Tuple[bool, Optional[str], bool, str]:
        """Validates SKILL.md metadata and scans security. Returns `(valid, err_msg, is_safe, scan_msg)`."""
        skill_md_path = os.path.join(skill_dir, "SKILL.md")
        if not os.path.exists(skill_md_path):
            return False, "Validation failed: 'SKILL.md' not found in the directory.", False, ""
        with open(skill_md_path, "r", encoding="utf-8") as f:
            raw_content = f.read()
        meta, _ = self.extract_frontmatter(raw_content)
        valid, msg = self.validate_skill_metadata(meta, base_name)
        if not valid:
            return False, f"Validation failed: {msg}", False, ""
        is_safe, scan_msg = self.scan_skill_security(raw_content)
        return True, None, is_safe, scan_msg

    def import_skill_folder(self, source_dir: str) -> Tuple[bool, str]:
        """Imports an entire skill folder into the skills directory."""
        if not os.path.isdir(source_dir):
            return False, f"Source '{source_dir}' is not a directory."

        base_name = os.path.basename(os.path.normpath(source_dir))
        dest_dir = os.path.join(SKILLS_DIR, base_name)

        valid, err_msg, is_safe, scan_msg = self._validate_skill_dir(source_dir, base_name)
        if not valid:
            return False, err_msg or "Validation failed."
        if os.path.exists(dest_dir):
            return False, f"Skill folder '{base_name}' already exists."

        create_checkpoint(f"Pre-Install Skill: {base_name}")
        shutil.copytree(source_dir, dest_dir)
        self._skills_cache = None

        if not is_safe:
            self.tracker.update_state(base_name, "quarantined")
            return True, f"Skill '{base_name}' imported but QUARANTINED due to security risks. Reason: {scan_msg}"

        self.tracker.get_record(base_name)
        return True, f"Skill folder '{base_name}' imported successfully."

    def import_skill_zip(self, zip_path: str) -> Tuple[bool, str]:
        """Extracts and imports a .zip skill."""
        if not os.path.isfile(zip_path) or not zip_path.endswith(".zip"):
            return False, f"Source '{zip_path}' is not a valid zip file."

        base_name = os.path.splitext(os.path.basename(zip_path))[0]
        dest_dir = os.path.join(SKILLS_DIR, base_name)
        if os.path.exists(dest_dir):
            return False, f"Skill folder '{base_name}' already exists."

        create_checkpoint(f"Pre-Install ZIP Skill: {base_name}")
        os.makedirs(dest_dir)

        try:
            with zipfile.ZipFile(zip_path, "r") as zip_ref:
                zip_ref.extractall(dest_dir)

            items = os.listdir(dest_dir)
            if len(items) == 1 and os.path.isdir(os.path.join(dest_dir, items[0])):
                subfolder = os.path.join(dest_dir, items[0])
                for item in os.listdir(subfolder):
                    shutil.move(os.path.join(subfolder, item), dest_dir)
                os.rmdir(subfolder)

            valid, err_msg, is_safe, scan_msg = self._validate_skill_dir(dest_dir, base_name)
            if not valid:
                shutil.rmtree(dest_dir)
                return False, err_msg or "Validation failed."

            if not is_safe:
                self.tracker.update_state(base_name, "quarantined")
                return True, f"Skill '{base_name}' imported but QUARANTINED. Reason: {scan_msg}"

            self.tracker.get_record(base_name)
            self._skills_cache = None
            return True, f"Skill zip '{base_name}' imported successfully."
        except Exception as e:
            if os.path.exists(dest_dir):
                shutil.rmtree(dest_dir)
            return False, f"Failed to extract zip: {e}"


skill_manager = SkillManager()


# ─── SkillCache: In-memory read cache (hermes-agent pattern) ─────────────────

class SkillCache:
    """Lightweight in-memory cache for skill SKILL.md content."""

    def __init__(self):
        self._cache: Dict[str, str] = {}

    def read_skill(self, skill_name: str) -> str:
        """Return skill content from cache; fall back to disk via SkillManager."""
        if skill_name not in self._cache:
            self._cache[skill_name] = skill_manager.read_skill(skill_name)
        return self._cache[skill_name]

    def invalidate(self, skill_name: str = None):
        """Invalidate one or all cached skills."""
        if skill_name:
            self._cache.pop(skill_name, None)
        else:
            self._cache.clear()

    def preload(self, skill_names):
        """Pre-warm the cache for a list of skill names."""
        for name in skill_names:
            self.read_skill(name)


skill_cache = SkillCache()


def load_preloaded_skills(skills: Optional[Union[str, List[str]]]) -> str:
    """Unified skill preloader for Chatbot, Cron, Workflows, and Kanban."""
    if not skills:
        return ""
    if isinstance(skills, str):
        skill_names = [s.strip() for s in skills.split(",") if s.strip()]
    elif isinstance(skills, (list, tuple, set)):
        skill_names = [str(s).strip() for s in skills if str(s).strip()]
    else:
        return ""

    blocks = []
    for skill_name in skill_names:
        skill_content = skill_cache.read_skill(skill_name)
        if skill_content and not skill_content.startswith("Error:"):
            blocks.append(f"\n\n=== Preloaded Skill: {skill_name} ===\n{skill_content}\n")
    return "".join(blocks)
