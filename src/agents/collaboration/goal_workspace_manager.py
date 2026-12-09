from __future__ import annotations
import os
import json
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)

class GoalWorkspaceManager:
    """Manages isolated file systems and artifacts for individual Executive Goals (Missions)."""

    ARTIFACT_FILENAMES = {
        "brief": "executive_brief.md",
        "executive_brief": "executive_brief.md",
        "specs": "specs.md",
        "diff": "diff.patch",
        "todos": "todos.json",
        "summary": "summary.md",
        "reconciliation": "reconciliation.csv",
        "scorecard": "scorecard.json",
        "pipeline": "pipeline.json",
        "deals": "pipeline.json",
        "quotation": "quotation_proposal.md",
        "quotation_proposal": "quotation_proposal.md",
        "draft": "draft.md",
        "qa_audit": "qa_audit.md",
        "audit": "qa_audit.md",
        "review_report": "review_report.md",
    }

    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = Path(base_dir).resolve() if base_dir else Path("workspaces").resolve()

    def _normalize_crew(self, crew_id: str) -> str:
        if crew_id in ("software_crew", "Fullstack Engineering Team", "fullstack_crew"):
            return "crew_default"
        return crew_id

    def get_crew_dir(self, crew_id: str) -> Path:
        resolved = self._normalize_crew(crew_id)
        p = (self.base_dir / resolved).resolve()
        if not p.exists() and (self.base_dir / "crew_default").exists() and resolved != "crew_default":
            return (self.base_dir / "crew_default").resolve()
        return p

    def get_goal_dir(self, crew_id: str, goal_id: str) -> Path:
        return (self.get_crew_dir(crew_id) / "goals" / goal_id).resolve()

    def ensure_goal_dir(self, crew_id: str, goal_id: str) -> Path:
        gdir = self.get_goal_dir(crew_id, goal_id)
        gdir.mkdir(parents=True, exist_ok=True)
        (gdir / "artifacts").mkdir(parents=True, exist_ok=True)
        return gdir

    def create_goal(
        self,
        crew_id: str,
        goal_id: str,
        title: str,
        description: str,
        status: str = "in_progress",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        self.ensure_goal_dir(crew_id, goal_id)
        try:
            from src.memory.db import memory_db
            repo = memory_db.crew_goal_repo
            created = repo.create_goal(
                crew_id=crew_id,
                title=title,
                raw_prompt=description,
                goal_id=goal_id,
                status=status,
                metadata=metadata
            )
            return created or {
                "id": goal_id,
                "goal_id": goal_id,
                "crew_id": crew_id,
                "title": title,
                "raw_prompt": description,
                "status": status,
                "metadata": metadata or {}
            }
        except Exception as e:
            logger.warning(f"[GoalWorkspaceManager] Failed saving goal to db: {e}")
            return {
                "id": goal_id,
                "goal_id": goal_id,
                "crew_id": crew_id,
                "title": title,
                "raw_prompt": description,
                "status": status,
                "metadata": metadata or {}
            }

    def resolve_filename(self, artifact_type: str) -> str:
        clean_name = os.path.basename(artifact_type.replace("\\", "/"))
        if "." in clean_name:
            return clean_name
        return self.ARTIFACT_FILENAMES.get(clean_name, f"{clean_name}.md")

    def resolve_artifact_path(self, crew_id: str, goal_id: str, artifact_type: str) -> Path:
        clean_name = os.path.basename(artifact_type.replace("\\", "/"))
        filename = self.resolve_filename(clean_name)
        goal_dir = self.get_goal_dir(crew_id, goal_id)
        target_path = (goal_dir / filename).resolve()

        if ".." in artifact_type or "/" in artifact_type or "\\" in artifact_type or not str(target_path).startswith(str(goal_dir)):
            raise ValueError(f"Access Denied: Path traversal detected in '{artifact_type}'")
        return target_path

    def read_artifact(self, crew_id: str, goal_id: Optional[str], artifact_type: str) -> Optional[str]:
        """
        Reads artifact for specified goal. If goal_id is provided, strictly searches only
        within the goal's directory (and its artifacts subfolder).
        Legacy fallback to shared/ or crew artifacts/ ONLY occurs when goal_id is None.
        """
        if ".." in artifact_type or "/" in artifact_type or "\\" in artifact_type:
            raise ValueError(f"Access Denied: Path traversal detected in '{artifact_type}'")

        clean_name = os.path.basename(artifact_type.replace("\\", "/"))
        filename = self.resolve_filename(clean_name)

        if goal_id:
            goal_dir = self.get_goal_dir(crew_id, goal_id)
            candidates = [
                (goal_dir / filename).resolve(),
                (goal_dir / "artifacts" / filename).resolve(),
                (self.base_dir / "crew_default" / "goals" / goal_id / filename).resolve(),
                (self.base_dir / "crew_default" / "goals" / goal_id / "artifacts" / filename).resolve()
            ]
            for cand in candidates:
                if cand.is_file():
                    try:
                        return cand.read_text(encoding="utf-8")
                    except Exception as e:
                        logger.error(f"[GoalWorkspaceManager] Failed reading goal artifact {cand}: {e}")
            # Strictly return None when goal_id is passed and file does not exist in goal folder
            return None

        # Fallback to legacy crew artifacts dir ONLY when goal_id is None
        crew_dir = self.get_crew_dir(crew_id)
        legacy_file = (crew_dir / "artifacts" / filename).resolve()
        if str(legacy_file).startswith(str(crew_dir)) and legacy_file.is_file():
            try:
                return legacy_file.read_text(encoding="utf-8")
            except Exception as e:
                logger.error(f"[GoalWorkspaceManager] Failed reading legacy artifact {legacy_file}: {e}")

        # Fallback to shared workspace ONLY when goal_id is None
        shared_file = (crew_dir / "shared" / filename).resolve()
        if str(shared_file).startswith(str(crew_dir)) and shared_file.is_file():
            try:
                return shared_file.read_text(encoding="utf-8")
            except Exception as e:
                logger.error(f"[GoalWorkspaceManager] Failed reading shared artifact {shared_file}: {e}")

        return None

    def write_artifact(self, crew_id: str, goal_id: str, artifact_type: str, content: str) -> Path:
        self.ensure_goal_dir(crew_id, goal_id)
        path = self.resolve_artifact_path(crew_id, goal_id, artifact_type)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def append_todo(self, crew_id: str, goal_id: str, todo_item: Dict[str, Any]) -> List[Dict[str, Any]]:
        self.ensure_goal_dir(crew_id, goal_id)
        todos_path = self.resolve_artifact_path(crew_id, goal_id, "todos")
        current_todos: List[Dict[str, Any]] = []
        if todos_path.is_file():
            try:
                current_todos = json.loads(todos_path.read_text(encoding="utf-8"))
                if not isinstance(current_todos, list):
                    current_todos = []
            except Exception as e:
                logger.error(f"[GoalWorkspaceManager] Failed parsing todos JSON from {todos_path}: {e}")
                current_todos = []

        current_todos.append(todo_item)
        todos_path.write_text(json.dumps(current_todos, indent=2, ensure_ascii=False), encoding="utf-8")
        return current_todos

    def list_goal_artifacts(self, crew_id: str, goal_id: Optional[str] = None) -> List[Dict[str, Any]]:
        seen_names = set()
        results = []

        def add_file(p: Path, source: str):
            if not p.is_file():
                return
            name = p.name
            if name.endswith(".md.md") or name.endswith(".tmp") or name == "executive_brief.md":
                return
            if name in seen_names:
                return
            seen_names.add(name)

            ext = p.suffix.lower()
            widget_type = "rich_doc"
            if ext in [".patch", ".diff"]:
                widget_type = "code_diff"
            elif ext in [".csv", ".tsv"]:
                widget_type = "spreadsheet"
            elif ext == ".json":
                if any(k in name.lower() for k in ["todo", "task", "kanban", "pipeline", "deals"]):
                    widget_type = "kanban"
                elif "scorecard" in name.lower():
                    widget_type = "scorecard"
                else:
                    widget_type = "rich_doc"
            elif ext in [".py", ".js", ".ts", ".jsx", ".tsx", ".sql", ".sh", ".bash", ".yaml", ".yml", ".html", ".css", ".xml"]:
                widget_type = "code_diff"

            label = name
            if name == "specs.md":
                label = "Đặc Tả Kỹ Thuật (specs.md)"
            elif name in ["diff.patch", "patch.diff"]:
                label = "Bản Vá Mã Nguồn (diff.patch)"
            elif name in ["todos.json", "tasks.json"]:
                label = "Danh Sách Nhiệm Vụ (todos.json)"
            elif name in ["qa_audit.md", "audit.md"]:
                label = "Kiểm Định & An Toàn (qa_audit.md)"
            elif name == "review_report.md":
                label = "Báo Cáo Thẩm Định (review_report.md)"
            elif name == "reconciliation.csv":
                label = "Đối Soát Công Nợ (reconciliation.csv)"
            elif name == "pipeline.json":
                label = "Phễu Công Việc (pipeline.json)"
            elif name == "scorecard.json":
                label = "Bảng Điểm Đánh Giá (scorecard.json)"
            elif name == "quotation_proposal.md":
                label = "Hồ Sơ Đề Xuất (quotation_proposal.md)"
            elif name == "draft.md":
                label = "Bản Thảo Nội Dung (draft.md)"
            else:
                stem_title = p.stem.replace("_", " ").replace("-", " ").title()
                if ext in [".yaml", ".yml"]:
                    label = f"Cấu Hình YAML ({name})"
                elif ext == ".sql":
                    label = f"Cơ Sở Dữ Liệu SQL ({name})"
                elif ext in [".py", ".js", ".ts", ".sh"]:
                    label = f"Mã Nguồn ({name})"
                elif ext in [".csv", ".tsv"]:
                    label = f"Bảng Tính ({name})"
                elif ext == ".json":
                    label = f"Dữ Liệu JSON ({name})"
                elif ext == ".md":
                    label = f"{stem_title} ({name})"
                else:
                    label = f"Tài Liệu ({name})"

            stem = p.stem
            artifact_key = stem if stem in self.ARTIFACT_FILENAMES else name

            results.append({
                "name": name,
                "label": label,
                "widget_type": widget_type,
                "artifact_key": artifact_key,
                "size_bytes": p.stat().st_size,
                "modified_at": p.stat().st_mtime,
                "source": source
            })

        # 1. Goal directory
        if goal_id:
            gdir = self.get_goal_dir(crew_id, goal_id)
            if gdir.is_dir():
                for p in sorted(gdir.rglob("*")):
                    add_file(p, source="goal")
            all_names = [a["name"] for a in results]
            for a in results:
                a["role"] = self.classify_artifact_role(a["name"], all_names)
            # Strictly return goal-scoped results when goal_id is specified
            return results

        # 2. Shared directory fallback ONLY when goal_id is None
        crew_dir = self.get_crew_dir(crew_id)
        shared_dir = crew_dir / "shared"
        if shared_dir.is_dir():
            for p in sorted(shared_dir.rglob("*")):
                add_file(p, source="shared")

        # 3. Artifacts directory fallback ONLY when goal_id is None
        art_dir = crew_dir / "artifacts"
        if art_dir.is_dir():
            for p in sorted(art_dir.rglob("*")):
                add_file(p, source="crew")

        all_names = [a["name"] for a in results]
        for a in results:
            a["role"] = self.classify_artifact_role(a["name"], all_names)
        return results

    @staticmethod
    def classify_artifact_role(filename: str, all_filenames: Optional[List[str]] = None) -> str:
        """
        Classifies an artifact into one of three roles:
        - 'primary': The comprehensive final deliverable (final_report.md, master_solution.md, final_deliverable.md, or executive_summary.md if no final_report exists).
        - 'audit': Internal peer reviews, security audits, and QA sign-offs (review_report.md, qa_audit.md, etc.).
        - 'supporting': Intermediate work products, research matrices, specifications, code patches.
        """
        name = os.path.basename(filename).lower()

        # 1. Audit reports
        if any(name.startswith(p) or name == p for p in [
            "review_report.md", "qa_audit.md", "security_review_report.md",
            "gdpr_audit_report.md", "sre_audit_report.md", "audit.md"
        ]) or "review" in name or "audit" in name:
            return "audit"

        # 2. Primary Deliverable candidates
        if name in ["final_report.md", "master_solution.md", "final_deliverable.md", "comprehensive_report.md"]:
            return "primary"

        # Fallback primary candidate if no final_report is present
        if all_filenames:
            has_dedicated_final = any(
                os.path.basename(f).lower() in ["final_report.md", "master_solution.md", "final_deliverable.md", "comprehensive_report.md"]
                for f in all_filenames
            )
            if not has_dedicated_final:
                if name == "executive_summary.md":
                    return "primary"
                elif name == "runbook.md" and "infrastructure_specs.md" in [os.path.basename(f).lower() for f in all_filenames]:
                    return "primary"
                elif name == "diff.patch" and "specs.md" in [os.path.basename(f).lower() for f in all_filenames]:
                    return "primary"

        return "supporting"

    def get_categorized_artifacts(self, crew_id: str, goal_id: Optional[str] = None) -> Dict[str, Any]:
        """Returns artifacts categorized into primary, supporting, and audit collections."""
        all_artifacts = self.list_goal_artifacts(crew_id, goal_id)
        all_names = [a["name"] for a in all_artifacts]

        primary = None
        supporting = []
        audit = []

        for art in all_artifacts:
            role = self.classify_artifact_role(art["name"], all_names)
            art["role"] = role
            if role == "primary" and primary is None:
                primary = art
            elif role == "audit":
                audit.append(art)
            else:
                supporting.append(art)

        # If no primary found yet, pick the first non-audit artifact as primary fallback
        if not primary and supporting:
            primary = supporting.pop(0)
            primary["role"] = "primary"

        return {
            "primary": primary,
            "supporting": supporting,
            "audit": audit,
            "all": all_artifacts
        }


goal_workspace_manager = GoalWorkspaceManager()

