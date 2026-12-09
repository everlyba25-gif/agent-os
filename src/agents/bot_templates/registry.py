"""
Bot Template Registry
Manages discovery, loading, category filtering, and instantiation
of enterprise bot templates inspired by xAI Grok Bot.
"""

import os
import json
import uuid
import logging
from typing import List, Dict, Any, Optional

from .schema import BotTemplate, BotRoutineDef
from src.memory.db import memory_db

logger = logging.getLogger(__name__)

DEFINITIONS_DIR = os.path.join(os.path.dirname(__file__), "definitions")


class BotTemplateRegistry:
    def __init__(self, definitions_dir: str = DEFINITIONS_DIR):
        self.definitions_dir = definitions_dir
        self._cache: Dict[str, BotTemplate] = {}
        self.load_templates()

    def load_templates(self) -> None:
        """Loads all JSON template definitions from the definitions directory."""
        self._cache.clear()
        if not os.path.exists(self.definitions_dir):
            os.makedirs(self.definitions_dir, exist_ok=True)
            return

        for filename in sorted(os.listdir(self.definitions_dir)):
            if filename.endswith(".json"):
                filepath = os.path.join(self.definitions_dir, filename)
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    template = BotTemplate(**data)
                    self._cache[template.id] = template
                except Exception as e:
                    logger.error(f"Failed to load bot template '{filename}': {e}")

    def get_all_templates(self, category: Optional[str] = None, pack: Optional[str] = None, include_deprecated: bool = True) -> List[Dict[str, Any]]:
        """
        Returns all registered templates as dictionaries.
        Optionally filters by department category, solution pack, or deprecation status.
        """
        if not self._cache:
            self.load_templates()

        def _to_dict(item):
            d = item.model_dump() if hasattr(item, "model_dump") else item.dict()
            # Infer solution pack if not explicitly set
            if not d.get("pack"):
                dept = (d.get("department") or "").lower()
                tid = (d.get("id") or "").lower()
                if "personal" in tid or "personal" in dept:
                    d["pack"] = "personal"
                elif dept in ["engineering", "design"]:
                    d["pack"] = "engineering"
                elif dept in ["research"]:
                    d["pack"] = "research"
                elif dept in ["content"]:
                    d["pack"] = "content"
                else:
                    d["pack"] = "business"
            return d

        templates = [_to_dict(t) for t in self._cache.values()]
        if not include_deprecated:
            templates = [t for t in templates if not t.get("deprecated")]
        if category and category.lower() != "all":
            templates = [t for t in templates if t.get("department", "").lower() == category.lower()]
        if pack and pack.lower() != "all":
            templates = [t for t in templates if t.get("pack", "").lower() == pack.lower()]
        return templates

    def get_template(self, template_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves a single template by ID."""
        if not self._cache:
            self.load_templates()
        tpl = self._cache.get(template_id)
        if not tpl:
            return None
        return tpl.model_dump() if hasattr(tpl, "model_dump") else tpl.dict()

    def instantiate(self, template_id: str, overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Instantiates an AI Employee from a template with optional overrides.
        Persists the newly created employee to memory_db and registers routines if enabled.
        """
        tpl_data = self.get_template(template_id)
        if not tpl_data:
            raise ValueError(f"Template '{template_id}' not found")

        overrides = overrides or {}
        emp_id = overrides.get("id") or f"emp_{template_id}_{uuid.uuid4().hex[:6]}"
        name = overrides.get("custom_name") or overrides.get("name") or tpl_data["name"]
        department = overrides.get("department") or tpl_data["department"]
        role_title = overrides.get("role_title") or tpl_data["role_title"]
        avatar = overrides.get("avatar") or tpl_data["avatar"]

        # 4 Pillars Data
        responsibilities = overrides.get("responsibilities") or tpl_data.get("responsibilities", [])
        non_goals = overrides.get("non_goals") or tpl_data.get("non_goals", [])
        working_state_files = overrides.get("working_state_files") or tpl_data.get("working_state_files", [])
        allowed_tools = overrides.get("allowed_tools") or tpl_data.get("allowed_tools", [])
        allowed_skills = overrides.get("allowed_skills") or tpl_data.get("allowed_skills", [])
        user_prefs = overrides.get("user_prefs") or tpl_data.get("user_prefs_schema", {})

        # Governance & Model Overrides
        execution_mode = overrides.get("execution_mode") or tpl_data.get("execution_mode", "SANDBOX_WRITE")
        llm_provider = overrides.get("llm_provider") or tpl_data.get("llm_provider", "OpenRouter")
        model = overrides.get("model") or tpl_data.get("model", "deepseek/deepseek-v4-flash")
        fallback_model = overrides.get("fallback_model") or tpl_data.get("fallback_model", "")
        temperature = float(overrides.get("temperature", tpl_data.get("temperature", 0.2)))
        max_iterations = int(overrides.get("max_iterations", tpl_data.get("max_iterations", 8)))
        token_budget = int(overrides.get("token_budget_per_task", tpl_data.get("token_budget_per_task", 50000)))
        require_approval = bool(overrides.get("require_human_approval", tpl_data.get("require_human_approval", False)))

        # Compile initial soul markdown with 4 pillars
        soul = overrides.get("soul_markdown") or tpl_data.get("soul_markdown") or ""
        role_summary = tpl_data.get("role_summary", "")

        employee_dict = {
            "id": emp_id,
            "name": name,
            "avatar": avatar,
            "role_title": role_title,
            "department": department,
            "reports_to": overrides.get("reports_to"),
            "is_human": False,
            "soul_markdown": soul,
            "input_expectation": f"Takes tasks relevant to {role_title}. Adheres to working state files.",
            "output_standards": "Produces structured Markdown/JSON reports without hallucinating beyond non-goals.",
            "responsibilities": responsibilities,
            "non_goals": non_goals,
            "working_state_files": working_state_files,
            "user_prefs": user_prefs,
            "allowed_tools": allowed_tools,
            "allowed_skills": allowed_skills,
            "execution_mode": execution_mode,
            "llm_provider": llm_provider,
            "model": model,
            "fallback_model": fallback_model,
            "temperature": temperature,
            "max_iterations": max_iterations,
            "token_budget_per_task": token_budget,
            "require_human_approval": require_approval,
        }

        # Save to database
        saved_employee = memory_db.save_employee(employee_dict)

        # Ensure agent_profile also exists in agent_profiles table for chatbot / workforce harmony
        try:
            if not memory_db.get_profile(name):
                memory_db.create_profile(
                    name=name,
                    provider=llm_provider,
                    model=model,
                    soul_content=soul,
                    color="#10b981",
                    is_chat_enabled=1,
                    max_iterations=max_iterations,
                    llm_timeout=15,
                )
        except Exception as pe:
            logger.warning(f"Could not auto-create agent profile for {name}: {pe}")

        # Handle Autonomous Routines registration if requested
        enable_routines = overrides.get("enable_routines", True)
        routines = tpl_data.get("routines", [])
        if enable_routines and routines:
            for r in routines:
                try:
                    memory_db.add_cron_task(
                        cron_expression=r.get("cron_expression", "0 8 * * 1-5"),
                        title=f"[{name}] {r.get('title', 'Routine')}",
                        description=f"Automated routine for employee {name} ({emp_id}): {r.get('description', '')}",
                        deliver_to=r.get("deliver_to", "Local"),
                        agent_profile=emp_id
                    )
                    logger.info(f"Registered routine '{r.get('title')}' for employee {emp_id}")
                except Exception as e:
                    logger.error(f"Failed to auto-register routine for {emp_id}: {e}")

        from src.agents.employee_manager import _normalize_employee_dict
        res = saved_employee or employee_dict
        return _normalize_employee_dict(res)


# Singleton instance
bot_template_registry = BotTemplateRegistry()
