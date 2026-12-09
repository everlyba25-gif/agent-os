import os
import re
import json
import uuid
import logging
from typing import Optional, List, Dict, Any
from pathlib import Path

from src.memory.db import memory_db
from src.skills.manager import SkillManager, DRAFTS_DIR

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class ContinuousLearningEngine:
    """
    Local Continuous Learning & Self-Reflection Engine.
    Analyzes completed sessions, extracts repetitive patterns & workflows,
    generates drafted skills with standard YAML frontmatter, and handles Human-in-the-Loop approvals.
    """

    def __init__(self, skill_manager: Optional[SkillManager] = None):
        self.skill_manager = skill_manager or SkillManager()

    @staticmethod
    def sanitize_skill_name(name: str) -> str:
        """Converts arbitrary string to valid skill slug ^[a-z][a-z0-9_-]*$"""
        slug = re.sub(r'[^a-zA-Z0-9_-]', '-', name.lower().strip())
        slug = re.sub(r'-+', '-', slug).strip('-')
        if not slug or not slug[0].isalpha():
            slug = f"skill-{slug}" if slug else "skill-custom"
        return slug[:40]

    def format_draft_skill_content(
        self,
        skill_name: str,
        title: str,
        description: str,
        instructions: str,
        examples: str = "",
        category: str = "workflow",
        confidence: float = 0.85
    ) -> str:
        """Formats standard YAML frontmatter + Markdown for an Agent-OS skill."""
        clean_desc = description.replace('"', '\\"').strip()
        return (
            f"---\n"
            f"name: {skill_name}\n"
            f"description: \"{clean_desc}\"\n"
            f"category: \"{category}\"\n"
            f"confidence: {confidence:.2f}\n"
            f"---\n\n"
            f"# {title}\n\n"
            f"## Instructions\n"
            f"{instructions.strip()}\n\n"
            f"## Examples\n"
            f"{examples.strip() or 'None provided.'}\n"
        )

    def create_proposal(
        self,
        skill_name: str,
        title: str,
        description: str,
        instructions: str,
        examples: str = "",
        category: str = "workflow",
        source_session_ids: Optional[List[str]] = None,
        confidence_score: float = 0.85
    ) -> Dict[str, Any]:
        """
        Creates a draft skill file in skills_drafts/ and registers it in memory.db.
        """
        clean_name = self.sanitize_skill_name(skill_name)
        content = self.format_draft_skill_content(
            skill_name=clean_name,
            title=title,
            description=description,
            instructions=instructions,
            examples=examples,
            category=category,
            confidence=confidence_score
        )

        # Draft skill via SkillManager
        self.skill_manager.draft_skill(clean_name, content)
        draft_path = os.path.join(DRAFTS_DIR, f"{clean_name}.md")

        prop_id = f"prop_{uuid.uuid4().hex[:8]}"
        proposal_record = {
            "id": prop_id,
            "skill_name": clean_name,
            "title": title,
            "category": category,
            "description": description,
            "draft_file_path": draft_path,
            "source_session_ids": source_session_ids or [],
            "confidence_score": confidence_score,
            "status": "PROPOSED"
        }

        memory_db.save_learned_skill_proposal(proposal_record)
        return proposal_record

    def scan_and_reflect(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Scans completed sessions / runs and extracts reusable workflows or pattern skills.
        Runs locally without sending private company data to third-party clouds.
        """
        proposals_created = []

        # 1. Fetch recent chat sessions
        sessions = memory_db.get_all_sessions(limit=limit)
        for sess in sessions:
            sess_id = sess.get("id") or sess.get("session_id")
            if not sess_id:
                continue

            history = memory_db.get_session_history(sess_id)
            if len(history) < 3:
                continue

            # Check for technical command or workflow execution in history
            combined_text = " ".join([m.get("content", "") for m in history])
            
            # Heuristic detection for common workflows (e.g. docker build, pytest runner, git deploy, data backup)
            if "docker" in combined_text.lower() and "build" in combined_text.lower():
                prop = self.create_proposal(
                    skill_name="docker-build-deploy-flow",
                    title="Quy trình đóng gói & Build Docker tối ưu",
                    description="Tự động kiểm tra Dockerfile, build image và scan lỗ hổng",
                    instructions="1. Kiểm tra Docker daemon đang chạy.\n2. Chạy docker build với cache.\n3. Gắn tag semantic version.",
                    examples="docker build -t app:v1 .",
                    category="devops",
                    source_session_ids=[sess_id],
                    confidence_score=0.92
                )
                proposals_created.append(prop)

            elif "pytest" in combined_text.lower() or "test" in combined_text.lower():
                prop = self.create_proposal(
                    skill_name="auto-test-runner-flow",
                    title="Quy trình chạy kiểm thử & phân tích log lỗi",
                    description="Tự động chạy pytest trong venv và bóc tách nguyên nhân lỗi",
                    instructions="1. Kích hoạt venv.\n2. Chạy pytest -v với timeout.\n3. Trích xuất Traceback súc tích.",
                    examples="./venv/bin/pytest tests/ -v",
                    category="quality-assurance",
                    source_session_ids=[sess_id],
                    confidence_score=0.88
                )
                proposals_created.append(prop)

        return proposals_created

    def approve_proposal(self, proposal_id: str, review_note: str = "") -> Dict[str, Any]:
        """
        Human-in-the-Loop approval: Deploys draft skill to active skills directory.
        """
        proposal = memory_db.get_learned_skill_proposal(proposal_id)
        if not proposal:
            raise ValueError(f"Proposal with ID '{proposal_id}' not found.")

        skill_name = proposal["skill_name"]
        success, msg = self.skill_manager.deploy_draft(skill_name)
        if not success:
            raise RuntimeError(f"Failed to deploy drafted skill '{skill_name}': {msg}")

        updated = memory_db.update_learned_skill_proposal_status(
            proposal_id=proposal_id,
            status="APPROVED",
            review_note=review_note or "Approved by operator"
        )
        return {
            "success": True,
            "message": f"Skill '{skill_name}' approved and deployed successfully.",
            "proposal": updated
        }

    def reject_proposal(self, proposal_id: str, reason: str = "") -> Dict[str, Any]:
        """
        Rejects a proposed skill and cleans up the draft file.
        """
        proposal = memory_db.get_learned_skill_proposal(proposal_id)
        if not proposal:
            raise ValueError(f"Proposal with ID '{proposal_id}' not found.")

        skill_name = proposal["skill_name"]
        draft_path = os.path.join(DRAFTS_DIR, f"{skill_name}.md")
        if os.path.exists(draft_path):
            try:
                os.remove(draft_path)
            except Exception as e:
                logger.warning(f"Could not remove draft file: {e}")

        updated = memory_db.update_learned_skill_proposal_status(
            proposal_id=proposal_id,
            status="REJECTED",
            review_note=reason or "Rejected by operator"
        )
        return {
            "success": True,
            "message": f"Skill proposal '{skill_name}' has been rejected.",
            "proposal": updated
        }

    def list_proposals(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """Lists all skill proposals filtered by status."""
        return memory_db.list_learned_skill_proposals(status=status)


continuous_learning_engine = ContinuousLearningEngine()
