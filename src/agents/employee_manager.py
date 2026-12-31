"""
Employee Manager — AI Digital Workforce Registry & Runtime
===========================================================
Manages AI Employee lifecycles, role-based tool resolution,
System Prompt (Soul) compilation, and execution containment.
"""

import os
import json
import logging
from typing import Optional, Dict, Any, List
from src.memory.db import memory_db
from src.agents.harness import (
    HarnessConfig,
    create_harnessed_executor,
    get_sandboxed_tools,
    get_write_file_tool,
    get_terminal_tool,
    cron_write_file,
    cron_terminal,
    kanban_write_file,
    kanban_terminal,
)
from src.api.tools import AGENT_TOOLS

logger = logging.getLogger(__name__)

# Fallback default tools if none specified
DEFAULT_TOOL_NAMES = ["memory", "read_file", "write_file"]


def _normalize_employee_dict(emp: Dict[str, Any]) -> Dict[str, Any]:
    """Helper to ensure JSON-encoded columns are deserialized to Python structures safely."""
    list_fields = ["allowed_tools", "allowed_skills", "responsibilities", "non_goals", "working_state_files"]
    for field in list_fields:
        val = emp.get(field)
        if isinstance(val, str):
            try:
                emp[field] = json.loads(val)
            except Exception:
                emp[field] = []
        elif val is None:
            emp[field] = []
        elif not isinstance(val, list):
            emp[field] = [str(val)]

    prefs = emp.get("user_prefs")
    if isinstance(prefs, str):
        try:
            emp["user_prefs"] = json.loads(prefs)
        except Exception:
            emp["user_prefs"] = {}
    elif prefs is None or not isinstance(prefs, dict):
        emp["user_prefs"] = {}

    return emp


class EmployeeManager:
    """Manager class for loading and preparing AI Employees for execution."""

    @staticmethod
    def get_all_employees() -> List[Dict[str, Any]]:
        """Returns all registered employees (AI and Human)."""
        employees = memory_db.get_employees()
        return [_normalize_employee_dict(emp) for emp in employees]

    @staticmethod
    def get_employee(employee_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a specific employee by ID."""
        emp = memory_db.get_employee(employee_id)
        if not emp:
            return None
        return _normalize_employee_dict(emp)

    @staticmethod
    def resolve_tools_for_employee(emp: Dict[str, Any], subfolder_context: str = "kanban") -> List[Any]:
        """
        Resolves actual LangChain tools for the employee based on their allowed_tools permissions.
        Enforces path containment using isolated write_file and terminal wrappers.
        """
        allowed_tool_names = emp.get("allowed_tools", [])
        if not allowed_tool_names:
            allowed_tool_names = DEFAULT_TOOL_NAMES

        # Resolve sandboxed tools
        filtered_tools = get_sandboxed_tools(subfolder_context)
        tool_map = {t.name: t for t in filtered_tools}

        if "all" in allowed_tool_names:
            return filtered_tools

        resolved = []
        for name in allowed_tool_names:
            if name in tool_map:
                resolved.append(tool_map[name])
            elif name == "write_file":
                resolved.append(get_write_file_tool())
            elif name == "terminal":
                resolved.append(get_terminal_tool())

        return resolved

    @staticmethod
    def build_system_prompt(emp: Dict[str, Any], task_context: Optional[Dict[str, Any]] = None) -> str:
        """
        Compiles the full System Prompt for an AI Employee including 4-Pillar Grok Bot Blueprint:
        - Role Identity & Title
        - Strict Role Boundaries (Core Responsibilities vs Explicit Non-Goals)
        - Working State as Single Source of Truth
        - Modular Skills & Playbooks SOP
        - Input/Output Standards and Upstream Task Context
        """
        soul = emp.get("soul_markdown", "").strip()
        role_title = emp.get("role_title", "Specialist")
        name = emp.get("name", "AI Employee")
        department = emp.get("department", "Operations")
        input_exp = emp.get("input_expectation", "").strip()
        output_std = emp.get("output_standards", "").strip()

        # Parse 4-pillar fields
        responsibilities = emp.get("responsibilities") or []
        if isinstance(responsibilities, str):
            try:
                responsibilities = json.loads(responsibilities)
            except Exception:
                responsibilities = [r.strip() for r in responsibilities.split("\n") if r.strip()]

        non_goals = emp.get("non_goals") or []
        if isinstance(non_goals, str):
            try:
                non_goals = json.loads(non_goals)
            except Exception:
                non_goals = [ng.strip() for ng in non_goals.split("\n") if ng.strip()]

        working_state_files = emp.get("working_state_files") or []
        if isinstance(working_state_files, str):
            try:
                working_state_files = json.loads(working_state_files)
            except Exception:
                working_state_files = [ws.strip() for ws in working_state_files.split("\n") if ws.strip()]

        allowed_skills = emp.get("allowed_skills") or []
        if isinstance(allowed_skills, str):
            try:
                allowed_skills = json.loads(allowed_skills)
            except Exception:
                allowed_skills = []

        sections = [
            f"# IDENTITY & ROLE: {name} ({role_title})",
            f"Department: {department}",
            "",
            "## CORE DIRECTIVE (SOUL):",
            soul if soul else f"You are {name}, performing your job as {role_title} with maximum precision.",
        ]

        if responsibilities or non_goals:
            sections.extend([
                "",
                "## STRICT ROLE BOUNDARIES:"
            ])
            if responsibilities:
                sections.append("### CORE RESPONSIBILITIES (What you MUST do):")
                for r in responsibilities:
                    clean_r = r.lstrip("-* ").strip()
                    sections.append(f"- {clean_r}")
            if non_goals:
                sections.append("### EXPLICIT NON-GOALS (What you must NEVER do):")
                for ng in non_goals:
                    clean_ng = ng.lstrip("-* ").strip()
                    sections.append(f"- {clean_ng}")

        if working_state_files:
            sections.extend([
                "",
                "## WORKING STATE AS SOURCE OF TRUTH:",
                "All progress and deliverables must be persisted to the following files. Do not rely on unwritten conversation context:",
            ])
            for wf in working_state_files:
                sections.append(f"- `{wf}`")

        if allowed_skills:
            sections.extend([
                "",
                "## PLAYBOOKS & SKILLS (SOP):",
                f"You are certified in the following playbooks: {', '.join(allowed_skills)}.",
                "Follow established procedures for these domains without skipping validation steps."
            ])

        if input_exp:
            sections.extend([
                "",
                "## INPUT SPECIFICATION:",
                input_exp
            ])

        if output_std:
            sections.extend([
                "",
                "## OUTPUT STANDARDS & QUALITY CRITERIA:",
                output_std
            ])

        if task_context:
            sections.extend([
                "",
                "## CURRENT TASK EXECUTION CONTEXT:",
                f"- Project: {task_context.get('project_name', 'General')}",
                f"- Task ID: {task_context.get('task_id', 'N/A')}",
                f"- Title: {task_context.get('task_title', 'Untitled Task')}",
            ])
            if task_context.get("upstream_artifacts"):
                sections.append(f"- Upstream Artifacts Available: {json.dumps(task_context.get('upstream_artifacts'), ensure_ascii=False)}")
            if task_context.get("user_feedback"):
                sections.append(f"- User Feedback / Correction to Incorporate: {task_context.get('user_feedback')}")

        sections.extend([
            "",
            "## EXECUTION GUIDELINES:",
            "1. Deliver structured, rigorous, and actionable outputs.",
            "2. When creating files or writing code, place them inside your designated task workspace folder.",
            "3. Provide clear summaries and indicate explicitly when work is complete.",
        ])

        return "\n".join(sections)

    @staticmethod
    def create_harness_config(emp: Dict[str, Any], subfolder_path: str = "kanban", tools: Optional[List[Any]] = None) -> HarnessConfig:
        """Creates a customized HarnessConfig bound to this employee's governance rules."""
        resolved_tools = tools if tools is not None else EmployeeManager.resolve_tools_for_employee(emp, subfolder_context=subfolder_path)
        return HarnessConfig(
            tools=resolved_tools,
            max_iterations=int(emp.get("max_iterations", 8)),
            max_execution_time=180,
            surface=f"employee_{emp.get('id', 'default')}"
        )


employee_manager = EmployeeManager()
