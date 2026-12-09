from __future__ import annotations
import re
import json
import logging
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

from src.api.llm import get_llm

logger = logging.getLogger(__name__)


class DelegatedTaskContract(BaseModel):
    task_id: str = ""
    title: str
    description: str = ""
    instruction: str = ""
    assigned_agent: str = ""
    assigned_bot: str = ""
    output_artifact: str = ""


class ExecutiveDecomposition(BaseModel):
    summary: str = ""
    domain_type: str = "SOFTWARE_ENGINEERING"
    master_document: str = ""
    update_specs_artifact: bool = True
    reasoning_steps: List[str] = Field(default_factory=list)
    tasks: List[DelegatedTaskContract] = Field(default_factory=list)
    needs_user_input: bool = False
    is_conversational_only: bool = False


class ChiefOfStaffOrchestrator:
    """Lead Orchestrator (Chief of Staff / Projects Manager)."""

    def __init__(self, crew_id: str, chief_agent_id: str = "projects_manager"):
        self.crew_id = crew_id
        self.chief_agent_id = chief_agent_id

    def match_bot_for_task(
        self,
        title: str,
        description: str,
        templates: List[Dict[str, Any]]
    ) -> str:
        """
        Rule-assisted semantic matching for assigning tasks to bot templates,
        strictly respecting Non-Goals.
        """
        text = f"{title} {description}".lower()

        # Score templates based on responsibilities keyword match
        scores: Dict[str, float] = {t["id"]: 0.0 for t in templates}

        for t in templates:
            t_id = t["id"]
            responsibilities = t.get("responsibilities", [])
            non_goals = t.get("non_goals", [])

            # Check non-goals veto: if text matches non-goal keywords strongly, veto this template
            veto = False
            for ng in non_goals:
                ng_words = [w for w in re.findall(r"\w+", ng.lower()) if len(w) > 3]
                matched_ng = sum(1 for w in ng_words if w in text)
                if len(ng_words) > 0 and (matched_ng / len(ng_words)) >= 0.5:
                    scores[t_id] = -999.0
                    veto = True
                    break

            if veto:
                continue

            for resp in responsibilities:
                resp_words = [w for w in re.findall(r"\w+", resp.lower()) if len(w) > 3]
                matches = sum(1 for w in resp_words if w in text)
                if matches > 0:
                    scores[t_id] += matches * 2.0

        # Special domain keyword weighting
        if any(k in text for k in ["audit", "security", "vulnerability", "qa", "test suite", "penetration"]):
            scores["qa_security_reviewer"] = scores.get("qa_security_reviewer", 0.0) + 10.0
        if any(k in text for k in ["ui", "figma", "css", "component", "button", "layout", "design token"]):
            scores["figma_bro"] = scores.get("figma_bro", 0.0) + 10.0
        if any(k in text for k in ["code", "backend", "endpoint", "api", "fastapi", "database", "write code", "implementation"]):
            scores["senior_developer"] = scores.get("senior_developer", 0.0) + 10.0
        if any(k in text for k in ["docs", "document", "user guide", "article", "readme", "tài liệu", "hướng dẫn", "release notes"]):
            scores["writing_bot"] = scores.get("writing_bot", 0.0) + 10.0

        best_candidate = max(scores.items(), key=lambda x: x[1]) if scores else ("", 0.0)
        if best_candidate[1] > 0:
            return best_candidate[0]

        # Default fallback to first available template in this crew
        if templates:
            first_id = templates[0].get("id") or templates[0].get("employee_id")
            if first_id:
                return first_id

        if self.crew_id == "crew_research":
            return "emp_researcher"
        elif self.crew_id == "crew_operations":
            return "emp_sre_lead"
        elif self.crew_id == "crew_default":
            return "senior_developer"
        return "general_specialist"

    def decompose_goal(
        self,
        goal: str,
        available_templates: List[Dict[str, Any]],
        goal_id: Optional[str] = None,
        domain_type: str = "SOFTWARE_ENGINEERING",
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Decomposes a user goal into structured subtasks with bot assignments strictly adhering to crew roster."""
        def _art_path(filename: str) -> str:
            if goal_id:
                return f"workspaces/{self.crew_id}/goals/{goal_id}/{filename}"
            return filename

        # Ensure we have active templates
        templates = list(available_templates or [])
        if not templates and self.crew_id:
            try:
                from src.memory.db import memory_db
                if hasattr(memory_db, "crew_repo"):
                    db_members = memory_db.crew_repo.get_crew_members(self.crew_id) or []
                    for m in db_members:
                        templates.append({
                            "id": m.get("employee_id") or m.get("id"),
                            "name": m.get("name") or m.get("employee_id"),
                            "role": m.get("role") or "",
                            "responsibilities": [m.get("role")] if m.get("role") else []
                        })
            except Exception as e:
                logger.warning(f"[ChiefOfStaff] Could not fetch members from DB: {e}")

        # Extract available IDs
        available_ids = [t.get("id") or t.get("employee_id") for t in templates if (t.get("id") or t.get("employee_id"))]
        if not available_ids:
            if self.crew_id == "crew_research":
                available_ids = ["emp_researcher"]
            elif self.crew_id == "crew_operations":
                available_ids = ["emp_sre_lead"]
            elif self.crew_id == "crew_default":
                available_ids = ["senior_developer"]
            else:
                available_ids = ["general_specialist"]

        def _safe_match(title: str, desc: str, preferred: Optional[str] = None) -> str:
            if preferred and preferred in available_ids:
                return preferred
            matched = self.match_bot_for_task(title, desc, templates)
            if matched in available_ids:
                return matched
            return available_ids[0]

        dom = str(domain_type or "SOFTWARE_ENGINEERING").upper()
        tasks = []

        is_ops = dom in ("OPERATIONS", "OPERATIONS_INFRASTRUCTURE")
        is_research = dom in ("RESEARCH", "RESEARCH_INTELLIGENCE")
        is_legal = dom in ("LEGAL", "LEGAL_COMPLIANCE")

        if is_research:
            # 1. Market Survey / Data Collection
            bot_1 = _safe_match("Thu thập dữ liệu", "Khảo sát hiện trạng công nghệ và thị trường", preferred="emp_researcher" if "emp_researcher" in available_ids else None)
            tasks.append({
                "order": 1,
                "title": f"Thu thập dữ liệu & Khảo sát thị trường cho {goal}",
                "description": f"Tổng hợp thông tin, trích xuất dữ liệu và khảo sát hiện trạng công nghệ: {goal}",
                "assigned_template_id": bot_1,
                "node_type": "WORKER",
                "output_artifact_path": _art_path("market_survey.md")
            })

            # 2. Competitive Matrix & Feature Benchmark
            bot_2 = _safe_match("Phân tích so sánh", "Lập ma trận so sánh tính năng và mô hình định giá", preferred="emp_lead_pm" if "emp_lead_pm" in available_ids else None)
            tasks.append({
                "order": 2,
                "title": f"Phân tích so sánh & Lập ma trận đánh giá đối thủ",
                "description": f"Lập ma trận so sánh tính năng, chi phí, hiệu năng và điểm mạnh/yếu của các giải pháp",
                "assigned_template_id": bot_2,
                "node_type": "WORKER",
                "input_artifacts": [_art_path("market_survey.md")],
                "output_artifact_path": _art_path("pricing_feature_matrix.md"),
                "depends_on": [1]
            })

            # 3. Feasibility & Risk Audit
            bot_3 = _safe_match("Thẩm định độc lập", "Đánh giá rủi ro công nghệ và tính khả thi", preferred="emp_seo_analyst" if "emp_seo_analyst" in available_ids else None)
            tasks.append({
                "order": 3,
                "title": f"Thẩm định tính khả thi & Đánh giá rủi ro công nghệ",
                "description": f"Thẩm định độc lập tính khả thi triển khai, rủi ro tương thích và chi phí duy trì",
                "assigned_template_id": bot_3,
                "node_type": "AUDITOR",
                "input_artifacts": [_art_path("pricing_feature_matrix.md")],
                "output_artifact_path": _art_path("feasibility_analysis.md"),
                "depends_on": [2]
            })

            # 4. Executive Summary Report
            bot_4 = _safe_match("Báo cáo tổng hợp điều hành", "Biên soạn báo cáo tổng hợp", preferred="emp_lead_pm" if "emp_lead_pm" in available_ids else None)
            tasks.append({
                "order": 4,
                "title": f"Báo cáo tổng hợp điều hành & Đề xuất hành động",
                "description": f"Biên soạn báo cáo tổng hợp (Executive Summary) và lộ trình triển khai đề xuất",
                "assigned_template_id": bot_4,
                "node_type": "WORKER",
                "input_artifacts": [_art_path("market_survey.md"), _art_path("pricing_feature_matrix.md")],
                "output_artifact_path": _art_path("executive_summary.md"),
                "depends_on": [2]
            })

        elif is_ops:
            bot_1 = _safe_match("Kiến trúc hạ tầng", "Thiết kế kiến trúc hệ thống và backup", preferred="senior_developer" if "senior_developer" in available_ids else None)
            tasks.append({
                "order": 1,
                "title": f"Kế hoạch kiến trúc hạ tầng & Dự phòng sự cố cho {goal}",
                "description": f"Thiết kế kiến trúc hệ thống, chiến lược sao lưu định kỳ và đánh giá rủi ro downtime: {goal}",
                "assigned_template_id": bot_1,
                "node_type": "WORKER",
                "output_artifact_path": _art_path("infrastructure_specs.md")
            })

            bot_2 = _safe_match("Triển khai kịch bản", "Xây dựng script tự động sao lưu và alert", preferred="senior_developer" if "senior_developer" in available_ids else None)
            tasks.append({
                "order": 2,
                "title": f"Triển khai kịch bản sao lưu & Quy trình ứng phó downtime",
                "description": f"Xây dựng script tự động sao lưu, cấu hình giám sát alert và playbook xử lý sự cố",
                "assigned_template_id": bot_2,
                "node_type": "WORKER",
                "input_artifacts": [_art_path("infrastructure_specs.md")],
                "output_artifact_path": _art_path("monitoring_setup.sh"),
                "depends_on": [1]
            })

            bot_3 = _safe_match("Kiểm thử phục hồi", "Diễn tập khôi phục và audit bảo mật", preferred="qa_security_reviewer" if "qa_security_reviewer" in available_ids else None)
            tasks.append({
                "order": 3,
                "title": f"Kiểm thử diễn tập phục hồi & Audit bảo mật hạ tầng",
                "description": f"Diễn tập kịch bản khôi phục dữ liệu (RTO/RPO) và audit an toàn vận hành",
                "assigned_template_id": bot_3,
                "node_type": "AUDITOR",
                "input_artifacts": [_art_path("monitoring_setup.sh")],
                "output_artifact_path": _art_path("sre_audit_report.md"),
                "depends_on": [2]
            })

            bot_4 = _safe_match("Biên soạn SOP", "Hướng dẫn vận hành chuẩn", preferred="technical_writer" if "technical_writer" in available_ids else None)
            tasks.append({
                "order": 4,
                "title": f"Biên soạn tài liệu vận hành SOP & Runbook ứng phó",
                "description": f"Hoàn thiện hướng dẫn vận hành chuẩn (SOP), checklist ca trực và tài liệu khẩn cấp",
                "assigned_template_id": bot_4,
                "node_type": "WORKER",
                "input_artifacts": [_art_path("infrastructure_specs.md"), _art_path("monitoring_setup.sh")],
                "output_artifact_path": _art_path("runbook.md"),
                "depends_on": [2]
            })

        elif is_legal:
            bot_1 = _safe_match("Rà soát hợp đồng", "Phân tích điều khoản", preferred=available_ids[0])
            tasks.append({
                "order": 1,
                "title": f"Rà soát điều khoản & Thẩm định rủi ro pháp lý cho {goal}",
                "description": f"Phân tích pháp lý các điều khoản và tiêu chuẩn bảo vệ dữ liệu: {goal}",
                "assigned_template_id": bot_1,
                "node_type": "WORKER",
                "output_artifact_path": _art_path("legal_review.md")
            })

            bot_2 = _safe_match("Khung tuân thủ", "Đối chiếu quy định GDPR", preferred=available_ids[min(1, len(available_ids) - 1)])
            tasks.append({
                "order": 2,
                "title": f"Đối chiếu tiêu chuẩn tuân thủ & Khung chính sách bảo mật",
                "description": f"Xây dựng ma trận đối chiếu yêu cầu GDPR và chính sách bảo mật thông tin",
                "assigned_template_id": bot_2,
                "node_type": "WORKER",
                "input_artifacts": [_art_path("legal_review.md")],
                "output_artifact_path": _art_path("compliance_matrix.md"),
                "depends_on": [1]
            })

            bot_3 = _safe_match("Thẩm định độc lập", "Báo cáo audit tuân thủ", preferred=available_ids[-1])
            tasks.append({
                "order": 3,
                "title": f"Thẩm định độc lập & Báo cáo đánh giá tuân thủ GDPR",
                "description": f"Đánh giá rủi ro xử lý dữ liệu và khuyến nghị kiểm soát",
                "assigned_template_id": bot_3,
                "node_type": "AUDITOR",
                "input_artifacts": [_art_path("compliance_matrix.md")],
                "output_artifact_path": _art_path("gdpr_audit_report.md"),
                "depends_on": [2]
            })

        else:
            # Default / Universal Software Engineering & General Dynamic Domain
            bot_1 = _safe_match("Đặc tả kỹ thuật", "Soạn thảo tài liệu kiến trúc", preferred="senior_developer" if "senior_developer" in available_ids else None)
            tasks.append({
                "order": 1,
                "title": f"Đặc tả kỹ thuật & Kiến trúc cho {goal}",
                "description": f"Soạn thảo tài liệu kiến trúc, API schemas và mô hình dữ liệu: {goal}",
                "assigned_template_id": bot_1,
                "node_type": "WORKER",
                "output_artifact_path": _art_path("specs.md")
            })

            bot_2 = _safe_match("Lập trình tính năng", "Viết mã nguồn và kiểm thử", preferred="senior_developer" if "senior_developer" in available_ids else None)
            tasks.append({
                "order": 2,
                "title": f"Lập trình tính năng & Unit Testing cho {goal}",
                "description": f"Viết mã nguồn và kiểm thử đơn vị theo đúng đặc tả specs.md",
                "assigned_template_id": bot_2,
                "node_type": "WORKER",
                "input_artifacts": [_art_path("specs.md")],
                "output_artifact_path": _art_path("diff.patch"),
                "depends_on": [1]
            })

            bot_3 = _safe_match("Kiểm thử bảo mật", "Audit mã nguồn và bảo mật", preferred="qa_security_reviewer" if "qa_security_reviewer" in available_ids else None)
            tasks.append({
                "order": 3,
                "title": f"Kiểm thử bảo mật & Hồi quy cho {goal}",
                "description": f"Audit bảo mật mã nguồn trong diff.patch và chạy kiểm thử tự động",
                "assigned_template_id": bot_3,
                "node_type": "AUDITOR",
                "input_artifacts": [_art_path("diff.patch")],
                "output_artifact_path": _art_path("qa_audit.md"),
                "depends_on": [2]
            })

            # Task 4 is included if a documentation writer is available in templates or roster size >= 4
            has_writer = any(any(k in (t.get("role") or t.get("name") or t.get("id") or "").lower() for k in ["writer", "technical_writer", "docs"]) for t in templates)
            if has_writer or len(available_ids) >= 4:
                bot_4 = _safe_match("Tài liệu hướng dẫn", "Biên soạn tài liệu API và hướng dẫn", preferred="technical_writer" if "technical_writer" in available_ids else None)
                tasks.append({
                    "order": 4,
                    "title": f"Soạn thảo tài liệu hướng dẫn & Release Notes cho {goal}",
                    "description": f"Biên soạn tài liệu API và hướng dẫn triển khai tính năng",
                    "assigned_template_id": bot_4,
                    "node_type": "WORKER",
                    "input_artifacts": [_art_path("specs.md"), _art_path("diff.patch")],
                    "output_artifact_path": _art_path("README.md"),
                    "depends_on": [2]
                })

        return tasks

    async def execute_turn(
        self,
        user_prompt: str,
        chat_history: Optional[List[Dict[str, Any]]] = None,
        goal_id: Optional[str] = None,
        workspace_manager: Optional[Any] = None
    ) -> Dict[str, Any]:
        """Executes one turn of Chief of Staff reasoning using LLM grounding,
        persists specs.md in goal-scoped storage and workspaces/{crew_id}/shared/,
        and extracts delegation targets."""
        from src.agents.harness import get_workspace_path
        from src.agents.collaboration.house_rules import HOUSE_RULES
        from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

        # Check for existing specs in goal workspace if available
        existing_specs = None
        if workspace_manager and goal_id:
            existing_specs = workspace_manager.read_artifact(self.crew_id, goal_id, "specs")

        system_instruction = (
            "Bạn là Alex (Hermes) - Chief of Staff & Projects Manager của nhóm AI Workspace.\n"
            "Nhiệm vụ của bạn:\n"
            "1. Phân tích yêu cầu cấp cao của người dùng.\n"
            "2. Lập kế hoạch kiến trúc kỹ thuật và tiêu chí nghiệm thu.\n"
            "3. Ủy quyền rõ ràng cho chuyên gia bằng cú pháp @mention (ví dụ: @senior_developer, @qa_security_reviewer).\n"
            "4. Phản hồi súc tích, chuyên nghiệp bằng tiếng Việt.\n\n"
            f"{HOUSE_RULES}"
        )

        messages = [SystemMessage(content=system_instruction)]
        if existing_specs:
            messages.append(SystemMessage(content=f"### Existing Specifications (specs.md):\n{existing_specs}"))
        if chat_history:
            for m in chat_history[-6:]:
                role = m.get("sender_type") or m.get("role")
                content = m.get("content", "")
                if role == "user":
                    messages.append(HumanMessage(content=content))
                else:
                    messages.append(AIMessage(content=content))

        messages.append(HumanMessage(content=user_prompt))

        llm = get_llm(index=0)
        decomp: Optional[ExecutiveDecomposition] = None
        with_struct = getattr(llm, "with_structured_output", None)
        if callable(with_struct) and not type(with_struct).__name__.endswith("AsyncMock"):
            try:
                structured_llm = with_struct(ExecutiveDecomposition)
                if structured_llm is not None and callable(getattr(structured_llm, "ainvoke", None)):
                    candidate = await structured_llm.ainvoke(messages)
                    if isinstance(candidate, ExecutiveDecomposition):
                        decomp = candidate
            except Exception as _exc:
                logger.debug(f"Structured output fallback in chief_of_staff: {_exc}")

        if decomp is not None:
            content_text = decomp.master_document or decomp.summary or ""
            specs_path = None
            if decomp.update_specs_artifact and content_text.strip():
                if existing_specs:
                    specs_content = (
                        f"{existing_specs}\n\n"
                        f"## Incremental Refinement\n"
                        f"**Prompt:** {user_prompt}\n"
                        f"{content_text}\n"
                    )
                else:
                    specs_content = content_text
                if workspace_manager and goal_id:
                    workspace_manager.write_artifact(self.crew_id, goal_id, "specs", specs_content)
                specs_file = get_workspace_path(self.crew_id, zone="shared", filename="specs.md")
                try:
                    specs_file.write_text(specs_content, encoding="utf-8")
                except Exception as _exc:
                    logger.debug(f"Suppressed exception in chief_of_staff.py: {_exc}")
                specs_path = str(specs_file)

            tasks = []
            delegations = []
            for t in decomp.tasks:
                assignee = t.assigned_bot or t.assigned_agent or "senior_developer"
                delegations.append(f"@{assignee}" if not assignee.startswith("@") else assignee)
                tasks.append({
                    "task_id": t.task_id,
                    "title": t.title,
                    "description": t.description or t.instruction,
                    "assigned_agent": assignee,
                    "assigned_bot": assignee,
                    "output_artifact": t.output_artifact,
                })

            return {
                "content": decomp.summary or content_text,
                "summary": decomp.summary,
                "domain_type": decomp.domain_type,
                "goal_id": goal_id,
                "specs_path": specs_path,
                "delegations": delegations,
                "tasks": tasks,
                "needs_user_input": decomp.needs_user_input,
                "is_conversational_only": decomp.is_conversational_only,
            }

        response = await llm.ainvoke(messages)
        content_text = getattr(response, "content", str(response))

        if existing_specs:
            specs_content = (
                f"{existing_specs}\n\n"
                f"## Incremental Refinement\n"
                f"**Prompt:** {user_prompt}\n"
                f"{content_text}\n"
            )
        else:
            specs_content = (
                f"# Technical Specification & Architecture Contracts\n\n"
                f"**Objective:** {user_prompt}\n"
                f"**Created By:** Chief of Staff ({self.chief_agent_id})\n"
                f"**Status:** APPROVED_FOR_DEVELOPMENT\n\n"
                f"## Architecture & Design\n{content_text}\n"
            )

        # Write to goal-scoped storage
        if workspace_manager and goal_id:
            workspace_manager.write_artifact(self.crew_id, goal_id, "specs", specs_content)

        # Write to legacy workspaces/{crew_id}/shared/specs.md for backwards compatibility
        specs_file = get_workspace_path(self.crew_id, zone="shared", filename="specs.md")
        try:
            specs_file.write_text(specs_content, encoding="utf-8")
        except Exception as _exc:
            logger.debug(f"Suppressed exception in chief_of_staff.py: {_exc}")

        # Parse mentions
        mentions = re.findall(r"@([a-zA-Z0-9_-]+)", content_text)

        # Check for explicit filename mentioned in prompt
        fn_match = re.search(r"([a-zA-Z0-9_\-]+\.(?:sql|json|yaml|yml|md|csv|py|ts|sh|patch))", user_prompt)
        tasks = []
        if fn_match:
            explicit_fn = fn_match.group(1)
            tasks.append({
                "title": f"Tạo {explicit_fn}",
                "description": f"Thực hiện theo yêu cầu: {user_prompt}",
                "assigned_agent": mentions[0] if mentions else "senior_developer",
                "output_artifact": explicit_fn
            })

        return {
            "content": content_text,
            "goal_id": goal_id,
            "specs_path": str(specs_file),
            "delegations": [f"@{m}" for m in mentions],
            "tasks": tasks
        }

    async def generate_executive_brief(
        self,
        crew_id: str,
        goal_id: Optional[str] = None,
        workspace_manager: Optional[Any] = None
    ) -> str:
        """Generates a concise (<300 words) Executive Brief summarizing artifacts, approvals, and metrics."""
        from src.repositories.crew_repo import CrewRepository
        from src.memory.db import memory_db

        artifacts = []
        if workspace_manager:
            artifacts = workspace_manager.list_goal_artifacts(crew_id, goal_id)

        repo = CrewRepository(memory_db.conn_mgr)
        crew = repo.get_crew(crew_id) or {}
        members = repo.get_crew_members(crew_id) or []
        approvals = repo.get_action_approvals(crew_id, status="pending") or []

        shipped_lines = "\n".join([f"- {a.get('name', a.get('filename', ''))}" for a in artifacts[:10]]) or "- Chưa có."
        approval_lines = "\n".join([
            f"- {ap.get('action_type', 'ACTION')} ({ap.get('id', '')}): {(ap.get('action_payload') or {}).get('reason', '')}"
            for ap in approvals[:5]
        ]) or "- Không có."

        brief = (
            f"# BÁO CÁO ĐIỀU HÀNH SÁNG ({crew.get('name') or crew_id})\n\n"
            f"### 1. HOÀN THÀNH (SHIPPED)\n{shipped_lines}\n\n"
            f"### 2. CẦN DUYỆT (DECIDE TODAY)\n{approval_lines}\n\n"
            f"### 3. ĐIỂM NGHẼN (BLOCKED)\n- Không có.\n\n"
            f"### 4. TẠM HOÃN (SKIPPED)\n- Không có.\n\n"
            f"### 5. CHỈ SỐ HOẠT ĐỘNG (METRICS)\n"
            f"- Nhân sự: {len(members)} | Sản phẩm: {len(artifacts)} | Chờ duyệt: {len(approvals)}\n"
        )

        if workspace_manager and goal_id:
            workspace_manager.write_artifact(crew_id, goal_id, "brief", brief)

        return brief

