"""
Agent Repository — Profiles, AI Employees, Bot Templates, Routines, and Collaboration Patterns
"""

import json
import os
import threading
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.repositories.base import BaseRepository


# Simple TTL cache for active profile
_active_profile_cache: Dict[str, tuple[float, Optional[Dict[str, Any]]]] = {}
_active_profile_cache_lock = threading.Lock()
_ACTIVE_PROFILE_TTL = 30  # seconds


def _decrypt_profile_api_key(profile_dict: Dict[str, Any]) -> Dict[str, Any]:
    if profile_dict.get("api_key"):
        from src.safety.crypto import decrypt_secret

        profile_dict["api_key"] = decrypt_secret(profile_dict["api_key"])
    return profile_dict


def _parse_optional_int(val: Any, default: int) -> int:
    if val is None or str(val).strip() == "" or str(val).lower() == "none":
        return default
    try:
        return int(val)
    except (ValueError, TypeError):
        return default


def _parse_optional_bool(val: Any, default: bool) -> bool:
    if val is None or str(val).strip() == "" or str(val).lower() == "none":
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val)
    return str(val).lower() in ("true", "1", "yes")


def _ensure_json_str(val: Any, expected_type: type, default_str: str) -> str:
    if isinstance(val, expected_type):
        return json.dumps(val)
    return val if val is not None else default_str


def _parse_proposal_row(row: Any) -> Dict[str, Any]:
    res = dict(row)
    try:
        res["source_session_ids"] = json.loads(res.get("source_session_ids") or "[]")
    except Exception:
        res["source_session_ids"] = []
    return res


def _parse_pattern_row(row: Any) -> Dict[str, Any]:
    res = dict(row)
    if res.get("graph_definition_json"):
        try:
            res["graph_definition"] = json.loads(res["graph_definition_json"])
        except Exception:
            res["graph_definition"] = {}
    return res


class AgentRepository(BaseRepository):
    def get_profiles(self, include_tests: bool = False, decrypt_keys: bool = False) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM agent_profiles ORDER BY name ASC")
            rows = [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

        filtered = []
        for r in rows:
            if not include_tests and r["name"].startswith(("test_", "test-")):
                continue
            if r.get("api_key"):
                if decrypt_keys:
                    _decrypt_profile_api_key(r)
                else:
                    r["api_key"] = "••••••••"
            filtered.append(r)
        return filtered

    def list_profiles(self, include_tests: bool = False, decrypt_keys: bool = False) -> List[Dict[str, Any]]:
        return self.get_profiles(include_tests=include_tests, decrypt_keys=decrypt_keys)

    def get_profile_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM agent_profiles WHERE name = ? LIMIT 1", (name,))
            row = cursor.fetchone()
            return _decrypt_profile_api_key(dict(row)) if row else None
        finally:
            conn.close()

    def get_profile(self, name: str) -> Optional[Dict[str, Any]]:
        return self.get_profile_by_name(name)

    def get_active_profile(self) -> Dict[str, Any]:
        """Get the active profile with TTL caching to avoid repeated DB queries."""
        cache_key = "active_profile"
        now = time.time()

        # Check cache
        with _active_profile_cache_lock:
            if cache_key in _active_profile_cache:
                cached_time, cached_value = _active_profile_cache[cache_key]
                if now - cached_time < _ACTIVE_PROFILE_TTL and cached_value is not None:
                    return cached_value

        # Cache miss - query database
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM agent_profiles WHERE is_active = 1 LIMIT 1")
            row = cursor.fetchone()
            if row:
                result = _decrypt_profile_api_key(dict(row))
            else:
                result = {
                    "name": "default",
                    "provider": os.getenv("LLM_PROVIDER_NAME", "OpenRouter"),
                    "model": os.getenv("LLM_MODEL", "openrouter/owl-alpha"),
                    "gateway_status": "off",
                    "is_active": 1,
                    "soul_content": "",
                    "color": "#388bfd",
                    "llm_timeout": 15,
                    "is_chat_enabled": 1,
                }
        finally:
            conn.close()

        # Update cache
        with _active_profile_cache_lock:
            _active_profile_cache[cache_key] = (now, result)

        return result

    def _invalidate_active_profile_cache(self):
        """Invalidate the active profile cache."""
        with _active_profile_cache_lock:
            _active_profile_cache.clear()

    def set_active_profile(self, name: str):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("UPDATE agent_profiles SET is_active = 0")
            cursor.execute("UPDATE agent_profiles SET is_active = 1 WHERE LOWER(name) = LOWER(?)", (name,))
            conn.commit()
        finally:
            conn.close()
        self._invalidate_active_profile_cache()

    def create_profile(
        self,
        name: str,
        provider: str,
        model: str,
        gateway_status: str = "off",
        soul_content: str = "",
        color: str = "#388bfd",
        api_key: str = "",
        base_url: str = "",
        llm_timeout: int = 15,
        max_iterations: Optional[int] = None,
        auto_resume: Optional[bool] = None,
        max_auto_resumes: Optional[int] = None,
        soul_backup: Optional[str] = None,
        is_chat_enabled: Optional[bool] = 1,
        **kwargs,
    ):
        from src.safety.crypto import encrypt_secret

        enc_api_key = encrypt_secret(api_key)
        auto_res_val = int(auto_resume) if auto_resume is not None else None
        chat_val = 1 if (is_chat_enabled is True or is_chat_enabled == 1) else 0
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO agent_profiles
                (name, provider, model, gateway_status, is_active, soul_content, color, api_key, base_url, llm_timeout, max_iterations, auto_resume, max_auto_resumes, soul_backup, is_chat_enabled)
                VALUES (?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name, provider, model, gateway_status, soul_content, color,
                    enc_api_key, base_url, llm_timeout, max_iterations,
                    auto_res_val, max_auto_resumes, soul_backup, chat_val,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def update_profile(
        self,
        name: str,
        provider: str,
        model: str,
        soul_content: str = "",
        gateway_status: str = "off",
        color: str = "#388bfd",
        api_key: str = "",
        base_url: str = "",
        llm_timeout: int = 15,
        max_iterations: Optional[int] = None,
        auto_resume: Optional[bool] = None,
        max_auto_resumes: Optional[int] = None,
        is_chat_enabled: Optional[bool] = None,
        **kwargs,
    ):
        from src.safety.crypto import encrypt_secret

        enc_api_key = encrypt_secret(api_key)
        auto_res_val = int(auto_resume) if auto_resume is not None else None
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            base_params = [
                provider, model, soul_content, gateway_status, color,
                enc_api_key, base_url, llm_timeout, max_iterations, auto_res_val, max_auto_resumes,
            ]
            set_clause = (
                "provider = ?, model = ?, soul_content = ?, gateway_status = ?, color = ?, "
                "api_key = ?, base_url = ?, llm_timeout = ?, max_iterations = ?, auto_resume = ?, max_auto_resumes = ?"
            )
            if is_chat_enabled is not None:
                set_clause += ", is_chat_enabled = ?"
                base_params.append(1 if is_chat_enabled else 0)
            base_params.append(name)
            cursor.execute(f"UPDATE agent_profiles SET {set_clause} WHERE name = ?", base_params)
            conn.commit()
        finally:
            conn.close()

    def resolve_execution_config(self, profile_input=None) -> Dict[str, Any]:
        """Resolves effective execution limits (max_iterations, auto_resume, max_auto_resumes)."""
        prof = None
        if isinstance(profile_input, str) and profile_input.strip() and profile_input not in ("cron", "default"):
            prof = self.get_profile_by_name(profile_input)
        elif isinstance(profile_input, dict):
            prof = profile_input
        prof = prof or {}

        env_max_iter = int(os.getenv("AGENT_MAX_ITERATIONS", "25"))
        env_auto_res = os.getenv("AGENT_AUTO_RESUME", "false").lower() in ("true", "1", "yes")
        env_max_auto_res = int(os.getenv("AGENT_MAX_AUTO_RESUMES", "3"))

        return {
            "max_iterations": _parse_optional_int(prof.get("max_iterations"), env_max_iter),
            "auto_resume": _parse_optional_bool(prof.get("auto_resume"), env_auto_res),
            "max_auto_resumes": _parse_optional_int(prof.get("max_auto_resumes"), env_max_auto_res),
        }

    def delete_profile(self, name: str) -> bool:
        if name.lower() == "default":
            return False
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT is_active FROM agent_profiles WHERE name = ?", (name,))
            row = cursor.fetchone()
            if row and row[0] == 1:
                cursor.execute("UPDATE agent_profiles SET is_active = 1 WHERE name = 'default'")
            cursor.execute("DELETE FROM agent_profiles WHERE name = ?", (name,))
            deleted = cursor.rowcount > 0
            conn.commit()
            return deleted
        finally:
            conn.close()

    def toggle_profile_chat(self, name: str, is_chat_enabled: bool):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            chat_val = 1 if is_chat_enabled else 0
            cursor.execute("UPDATE agent_profiles SET is_chat_enabled = ? WHERE name = ?", (chat_val, name))
            try:
                cursor.execute("UPDATE ai_employees SET is_chat_enabled = ? WHERE name = ? OR id = ?", (chat_val, name, name))
            except Exception:
                pass
            conn.commit()
        finally:
            conn.close()

    def toggle_employee_chat(self, employee_id: str, is_chat_enabled: bool):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            chat_val = 1 if is_chat_enabled else 0
            cursor.execute("UPDATE ai_employees SET is_chat_enabled = ? WHERE id = ?", (chat_val, employee_id))
            try:
                cursor.execute("UPDATE agent_profiles SET is_chat_enabled = ? WHERE name = ?", (chat_val, employee_id))
            except Exception:
                pass
            conn.commit()
        finally:
            conn.close()

    # --- Digital Workforce / AI Employees ---
    def get_employees(self) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM ai_employees ORDER BY department ASC, name ASC")
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    def get_employee(self, employee_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM ai_employees WHERE id = ?", (employee_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def save_employee(self, data: Dict[str, Any]) -> Dict[str, Any]:
        emp_id = data.get("id")
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO ai_employees (
                    id, name, avatar, role_title, department, reports_to, is_human,
                    soul_markdown, input_expectation, output_standards, allowed_tools,
                    allowed_skills, execution_mode, llm_provider, model, fallback_model,
                    fallback_provider, fallback_base_url, fallback_api_key,
                    temperature, max_iterations, token_budget_per_task, require_human_approval,
                    is_chat_enabled, llm_timeout, auto_resume, max_auto_resumes,
                    responsibilities, non_goals, working_state_files, user_prefs, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name, avatar = excluded.avatar, role_title = excluded.role_title,
                    department = excluded.department, reports_to = excluded.reports_to, is_human = excluded.is_human,
                    soul_markdown = excluded.soul_markdown, input_expectation = excluded.input_expectation,
                    output_standards = excluded.output_standards, allowed_tools = excluded.allowed_tools,
                    allowed_skills = excluded.allowed_skills, execution_mode = excluded.execution_mode,
                    llm_provider = excluded.llm_provider, model = excluded.model, fallback_model = excluded.fallback_model,
                    fallback_provider = excluded.fallback_provider, fallback_base_url = excluded.fallback_base_url,
                    fallback_api_key = excluded.fallback_api_key, temperature = excluded.temperature,
                    max_iterations = excluded.max_iterations, token_budget_per_task = excluded.token_budget_per_task,
                    require_human_approval = excluded.require_human_approval, is_chat_enabled = excluded.is_chat_enabled,
                    llm_timeout = excluded.llm_timeout, auto_resume = excluded.auto_resume,
                    max_auto_resumes = excluded.max_auto_resumes, responsibilities = excluded.responsibilities,
                    non_goals = excluded.non_goals, working_state_files = excluded.working_state_files,
                    user_prefs = excluded.user_prefs, updated_at = CURRENT_TIMESTAMP
                """,
                (
                    emp_id,
                    data.get("name", "Unnamed Agent"),
                    data.get("avatar", "🤖"),
                    data.get("role_title", "Specialist"),
                    data.get("department", "Engineering"),
                    data.get("reports_to"),
                    1 if data.get("is_human") else 0,
                    data.get("soul_markdown", ""),
                    data.get("input_expectation", ""),
                    data.get("output_standards", ""),
                    _ensure_json_str(data.get("allowed_tools"), list, "[]"),
                    _ensure_json_str(data.get("allowed_skills"), list, "[]"),
                    data.get("execution_mode", "SANDBOX_WRITE"),
                    data.get("llm_provider", "OpenRouter"),
                    data.get("model", "deepseek/deepseek-v4-flash"),
                    data.get("fallback_model", ""),
                    data.get("fallback_provider", ""),
                    data.get("fallback_base_url", ""),
                    data.get("fallback_api_key", ""),
                    float(data.get("temperature", 0.2)),
                    int(data.get("max_iterations", 8)),
                    int(data.get("token_budget_per_task", 50000)),
                    1 if data.get("require_human_approval") else 0,
                    1 if (data.get("is_chat_enabled") in (True, 1, None)) else 0,
                    int(data.get("llm_timeout", 15)),
                    int(data["auto_resume"]) if data.get("auto_resume") is not None else None,
                    int(data["max_auto_resumes"]) if data.get("max_auto_resumes") is not None else None,
                    _ensure_json_str(data.get("responsibilities"), list, "[]"),
                    _ensure_json_str(data.get("non_goals"), list, "[]"),
                    _ensure_json_str(data.get("working_state_files"), list, "[]"),
                    _ensure_json_str(data.get("user_prefs"), dict, "{}"),
                ),
            )
            conn.commit()
        finally:
            conn.close()
        return self.get_employee(emp_id) or data

    def delete_employee(self, employee_id: str) -> bool:
        if employee_id in ("emp_human", "emp_lead_pm"):
            return False
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM ai_employees WHERE id = ?", (employee_id,))
            deleted = cursor.rowcount > 0
            conn.commit()
            return deleted
        finally:
            conn.close()

    # --- Employee Routines ---
    def get_employee_routines(self, employee_id: str) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM employee_routines WHERE employee_id = ? ORDER BY routine_name ASC", (employee_id,))
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    def get_employee_routine(self, routine_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM employee_routines WHERE id = ? LIMIT 1", (routine_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def create_employee_routine(
        self,
        employee_id: str,
        routine_name: str,
        cron_expression: str,
        action_type: str = "prompt",
        action_payload: str = "{}",
    ) -> Dict[str, Any]:
        rid = f"rt_{uuid.uuid4().hex[:8]}"
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO employee_routines (id, employee_id, routine_name, cron_expression, action_type, action_payload)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (rid, employee_id, routine_name, cron_expression, action_type, action_payload),
            )
            conn.commit()
        finally:
            conn.close()
        return self.get_employee_routine(rid)

    def update_employee_routine(self, routine_id: str, **kwargs) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            fields = [f"{k} = ?" for k in kwargs]
            vals = list(kwargs.values())
            if fields:
                fields.append("updated_at = CURRENT_TIMESTAMP")
                vals.append(routine_id)
                cursor.execute(f"UPDATE employee_routines SET {', '.join(fields)} WHERE id = ?", vals)
                conn.commit()
        finally:
            conn.close()
        return self.get_employee_routine(routine_id)

    def delete_employee_routine(self, routine_id: str) -> bool:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM employee_routines WHERE id = ?", (routine_id,))
            deleted = cursor.rowcount > 0
            conn.commit()
            return deleted
        finally:
            conn.close()

    # --- Collaboration Patterns ---
    def get_collaboration_patterns(self) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM collaboration_patterns ORDER BY category ASC, name ASC")
            return [_parse_pattern_row(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    def get_collaboration_pattern(self, pattern_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM collaboration_patterns WHERE id = ?", (pattern_id,))
            row = cursor.fetchone()
            return _parse_pattern_row(row) if row else None
        finally:
            conn.close()

    def save_collaboration_pattern(self, data: Dict[str, Any]) -> Dict[str, Any]:
        pid = data.get("id")
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO collaboration_patterns (id, name, description, category, graph_definition_json, updated_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name,
                    description = excluded.description,
                    category = excluded.category,
                    graph_definition_json = excluded.graph_definition_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    pid,
                    data.get("name", "Unnamed Pattern"),
                    data.get("description", ""),
                    data.get("category", "Development"),
                    _ensure_json_str(data.get("graph_definition"), dict, data.get("graph_definition_json", "{}")),
                ),
            )
            conn.commit()
        finally:
            conn.close()
        return self.get_collaboration_pattern(pid) or data

    def delete_collaboration_pattern(self, pattern_id: str) -> bool:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM collaboration_patterns WHERE id = ?", (pattern_id,))
            deleted = cursor.rowcount > 0
            conn.commit()
            return deleted
        finally:
            conn.close()

    # --- Compute Permissions ---
    def get_agent_compute_permissions(self, agent_id: str) -> Dict[str, Any]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM agent_compute_permissions WHERE agent_id = ?", (agent_id,))
            row = cursor.fetchone()
            if row:
                res = dict(row)
                return {
                    "agent_id": res["agent_id"],
                    "enabled": bool(res["enabled"]),
                    "allow_browser": bool(res["allow_browser"]),
                    "allow_files": bool(res["allow_files"]),
                    "allow_shell": bool(res["allow_shell"]),
                }
        finally:
            conn.close()
        return {"agent_id": agent_id, "enabled": True, "allow_browser": True, "allow_files": True, "allow_shell": False}

    def set_agent_compute_permissions(
        self,
        agent_id: str,
        enabled: bool = True,
        allow_browser: bool = True,
        allow_files: bool = True,
        allow_shell: bool = False,
    ) -> Dict[str, Any]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO agent_compute_permissions (agent_id, enabled, allow_browser, allow_files, allow_shell, updated_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(agent_id) DO UPDATE SET
                    enabled = excluded.enabled,
                    allow_browser = excluded.allow_browser,
                    allow_files = excluded.allow_files,
                    allow_shell = excluded.allow_shell,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (agent_id, int(enabled), int(allow_browser), int(allow_files), int(allow_shell)),
            )
            conn.commit()
        finally:
            conn.close()
        return self.get_agent_compute_permissions(agent_id)

    # --- Agent Sandboxes ---
    def get_or_create_sandbox(self, agent_id: str, sandbox_path: str) -> Dict[str, Any]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM agent_sandboxes WHERE agent_id = ?", (agent_id,))
            row = cursor.fetchone()
            if row:
                return dict(row)
            cursor.execute(
                """
                INSERT INTO agent_sandboxes (agent_id, sandbox_path, status, created_at, updated_at)
                VALUES (?, ?, 'IDLE', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """,
                (agent_id, sandbox_path),
            )
            conn.commit()
            cursor.execute("SELECT * FROM agent_sandboxes WHERE agent_id = ?", (agent_id,))
            return dict(cursor.fetchone())
        finally:
            conn.close()

    def get_sandbox(self, agent_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM agent_sandboxes WHERE agent_id = ?", (agent_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_sandboxes(self) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM agent_sandboxes ORDER BY updated_at DESC")
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    def update_sandbox_status(
        self,
        agent_id: str,
        status: str,
        takeover_by: Optional[str] = None,
        handover_note: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            now_ts = datetime.utcnow().isoformat()
            if status == "HUMAN_CONTROL":
                cursor.execute(
                    """
                    UPDATE agent_sandboxes
                    SET status = ?, takeover_by = ?, takeover_started_at = ?, updated_at = ?
                    WHERE agent_id = ?
                    """,
                    (status, takeover_by or "user", now_ts, now_ts, agent_id),
                )
            else:
                cursor.execute(
                    """
                    UPDATE agent_sandboxes
                    SET status = ?, takeover_by = NULL, last_handover_note = COALESCE(?, last_handover_note), updated_at = ?
                    WHERE agent_id = ?
                    """,
                    (status, handover_note, now_ts, agent_id),
                )
            conn.commit()
            cursor.execute("SELECT * FROM agent_sandboxes WHERE agent_id = ?", (agent_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def add_sandbox_audit_log(
        self,
        id: str,
        agent_id: str,
        actor_type: str,
        action_type: str,
        detail: str,
        result: Optional[str] = None,
    ) -> Dict[str, Any]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sandbox_audit_logs (id, agent_id, actor_type, action_type, detail, result, created_at)
                VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (id, agent_id, actor_type, action_type, detail, result),
            )
            conn.commit()
        finally:
            conn.close()
        return {
            "id": id,
            "agent_id": agent_id,
            "actor_type": actor_type,
            "action_type": action_type,
            "detail": detail,
            "result": result,
        }

    def list_sandbox_audit_logs(self, agent_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sandbox_audit_logs WHERE agent_id = ? ORDER BY created_at DESC LIMIT ?", (agent_id, limit))
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    # --- Learned Skills Proposals ---
    def save_learned_skill_proposal(self, proposal: Dict[str, Any]) -> Dict[str, Any]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO learned_skills_proposals (
                    id, skill_name, title, category, description, draft_file_path,
                    source_session_ids, confidence_score, status, review_note, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(skill_name) DO UPDATE SET
                    title = excluded.title,
                    category = excluded.category,
                    description = excluded.description,
                    draft_file_path = excluded.draft_file_path,
                    confidence_score = excluded.confidence_score,
                    status = excluded.status
                """,
                (
                    proposal["id"],
                    proposal["skill_name"],
                    proposal["title"],
                    proposal.get("category", "workflow"),
                    proposal["description"],
                    proposal["draft_file_path"],
                    json.dumps(proposal.get("source_session_ids", [])),
                    proposal.get("confidence_score", 0.8),
                    proposal.get("status", "PROPOSED"),
                    proposal.get("review_note"),
                ),
            )
            conn.commit()
        finally:
            conn.close()
        return proposal

    def get_learned_skill_proposal(self, proposal_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM learned_skills_proposals WHERE id = ?", (proposal_id,))
            row = cursor.fetchone()
            return _parse_proposal_row(row) if row else None
        finally:
            conn.close()

    def list_learned_skill_proposals(self, status: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if status:
                cursor.execute("SELECT * FROM learned_skills_proposals WHERE status = ? ORDER BY created_at DESC LIMIT ?", (status, limit))
            else:
                cursor.execute("SELECT * FROM learned_skills_proposals ORDER BY created_at DESC LIMIT ?", (limit,))
            return [_parse_proposal_row(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    def update_learned_skill_proposal_status(
        self,
        proposal_id: str,
        status: str,
        review_note: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            now_ts = datetime.utcnow().isoformat()
            cursor.execute(
                """
                UPDATE learned_skills_proposals
                SET status = ?, review_note = COALESCE(?, review_note), reviewed_at = ?
                WHERE id = ?
                """,
                (status, review_note, now_ts, proposal_id),
            )
            conn.commit()
            cursor.execute("SELECT * FROM learned_skills_proposals WHERE id = ?", (proposal_id,))
            row = cursor.fetchone()
            return _parse_proposal_row(row) if row else None
        finally:
            conn.close()
