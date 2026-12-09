"""
MemoryDB Facade — Backward-Compatible Gateway to Layered Domain Repositories
Maintains 100% method compatibility while delegating domain logic to specialized repositories.
"""
import os
import sqlite3
from typing import Optional, List, Dict, Any
from contextlib import contextmanager

from src.database.connection import DatabaseConnectionManager
from src.database.migrations.schema import init_all_tables, seed_builtin_workflows
from src.repositories.agent_repo import AgentRepository
from src.repositories.session_repo import SessionRepository
from src.repositories.space_repo import SpaceRepository
from src.repositories.kanban_repo import KanbanRepository
from src.repositories.automation_repo import AutomationRepository
from src.repositories.knowledge_repo import KnowledgeRepository
from src.repositories.crew_repo import CrewRepository
from src.repositories.crew_goal_repo import CrewGoalRepository


class MemoryDB:
    """Thin facade delegating domain operations to underlying domain repositories."""

    @property
    def db_path(self) -> str:
        return self._db_path

    @db_path.setter
    def db_path(self, val: str):
        self._db_path = val
        if hasattr(self, "conn_mgr") and self.conn_mgr is not None:
            self.conn_mgr.db_path = val

    @db_path.deleter
    def db_path(self):
        pass

    def __init__(self, db_path: Optional[str] = None, lazy: bool = False):
        self._db_path = db_path or os.getenv("DB_PATH", "memory.db")
        self._schema_initialized = False
        self.conn_mgr = DatabaseConnectionManager(
            self._db_path,
            on_first_connect=self._bootstrap_schema_on_conn,
        )

        # Domain Repositories (lightweight, no DB I/O until queried)
        self.agent_repo = AgentRepository(self.conn_mgr)
        self.session_repo = SessionRepository(self.conn_mgr)
        self.space_repo = SpaceRepository(self.conn_mgr)
        self.kanban_repo = KanbanRepository(self.conn_mgr)
        self.automation_repo = AutomationRepository(self.conn_mgr)
        self.knowledge_repo = KnowledgeRepository(self.conn_mgr)
        self.crew_repo = CrewRepository(self.conn_mgr)
        self.crew_goal_repo = CrewGoalRepository(self.conn_mgr)

        # Standard domain aliases
        self.agents = self.agent_repo
        self.sessions = self.session_repo
        self.spaces = self.space_repo
        self.kanban = self.kanban_repo
        self.automations = self.automation_repo
        self.knowledge = self.knowledge_repo
        self.crews = self.crew_repo

        if not lazy:
            self._init_db()

    def _ensure_initialized(self):
        if not self._schema_initialized:
            self._init_db()

    def get_connection(self) -> sqlite3.Connection:
        if self.conn_mgr.db_path != self._db_path:
            self.conn_mgr.db_path = self._db_path
        self._ensure_initialized()
        return self.conn_mgr.get_connection()

    @contextmanager
    def connection_scope(self):
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def close(self):
        if hasattr(self, "conn_mgr") and self.conn_mgr is not None:
            self.conn_mgr.close()

    @property
    def _pool(self):
        return self.conn_mgr._pool if hasattr(self, "conn_mgr") and self.conn_mgr is not None else None

    @property
    def pool(self):
        return self.conn_mgr._get_pool() if hasattr(self, "conn_mgr") and self.conn_mgr is not None else None

    def _bootstrap_schema_on_conn(self, conn: sqlite3.Connection):
        self._schema_initialized = True
        init_all_tables(conn)
        seed_builtin_workflows(conn)
        self.automation_repo.ensure_workflow_schedule_columns()

    def _init_db(self):
        self._schema_initialized = True
        self.conn_mgr._initialized = True
        conn = self.conn_mgr.get_connection()
        try:
            init_all_tables(conn)
            seed_builtin_workflows(conn)
            self.automation_repo.ensure_workflow_schedule_columns()
        finally:
            conn.close()

    def ensure_schema(self):
        return self._init_db()


    def redact_sensitive_data(self, content: str) -> str:
        return self.session_repo.redact_sensitive_data(content)

    def add_metric(self, token_count: int = 0, request_count: int = 1, api_latency: float = 0.0):
        with self.connection_scope() as conn:
            conn.execute(
                "INSERT INTO system_metrics (token_count, request_count, api_latency) VALUES (?, ?, ?)",
                (token_count, request_count, api_latency)
            )

    def record_metric(self, token_count: int = 0, request_count: int = 1, api_latency: float = 0.0):
        return self.add_metric(token_count=token_count, request_count=request_count, api_latency=api_latency)

    def get_metrics(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM system_metrics ORDER BY timestamp DESC LIMIT ?", (limit,))
            return [dict(r) for r in cursor.fetchall()]

    # ─── AGENT & EMPLOYEE DOMAIN ──────────────────────────────────────────────
    def get_profiles(self, *args, **kwargs): return self.agent_repo.get_profiles(*args, **kwargs)
    def list_profiles(self, *args, **kwargs): return self.agent_repo.list_profiles(*args, **kwargs)
    def get_profile_by_name(self, name: str): return self.agent_repo.get_profile_by_name(name)
    def get_profile(self, name: str): return self.agent_repo.get_profile(name)
    def get_active_profile(self): return self.agent_repo.get_active_profile()
    def set_active_profile(self, name: str): return self.agent_repo.set_active_profile(name)
    def create_profile(self, *args, **kwargs): return self.agent_repo.create_profile(*args, **kwargs)
    def update_profile(self, *args, **kwargs): return self.agent_repo.update_profile(*args, **kwargs)
    def delete_profile(self, name: str): return self.agent_repo.delete_profile(name)
    def toggle_profile_chat(self, name: str, is_chat_enabled: bool): return self.agent_repo.toggle_profile_chat(name, is_chat_enabled)
    def toggle_employee_chat(self, employee_id: str, is_chat_enabled: bool): return self.agent_repo.toggle_employee_chat(employee_id, is_chat_enabled)
    def resolve_execution_config(self, profile_input=None): return self.agent_repo.resolve_execution_config(profile_input)

    def get_employees(self): return self.agent_repo.get_employees()
    def get_employee(self, emp_id: str): return self.agent_repo.get_employee(emp_id)
    def save_employee(self, data: dict): return self.agent_repo.save_employee(data)
    def delete_employee(self, emp_id: str): return self.agent_repo.delete_employee(emp_id)

    def get_employee_routines(self, employee_id: str): return self.agent_repo.get_employee_routines(employee_id)
    def get_employee_routine(self, routine_id: str): return self.agent_repo.get_employee_routine(routine_id)
    def create_employee_routine(self, *args, **kwargs): return self.agent_repo.create_employee_routine(*args, **kwargs)
    def update_employee_routine(self, routine_id: str, **kwargs): return self.agent_repo.update_employee_routine(routine_id, **kwargs)
    def delete_employee_routine(self, routine_id: str): return self.agent_repo.delete_employee_routine(routine_id)

    def get_collaboration_patterns(self): return self.agent_repo.get_collaboration_patterns()
    def get_patterns(self): return self.agent_repo.get_collaboration_patterns()
    def get_collaboration_pattern(self, pattern_id: str): return self.agent_repo.get_collaboration_pattern(pattern_id)
    def save_collaboration_pattern(self, data: dict): return self.agent_repo.save_collaboration_pattern(data)
    def delete_collaboration_pattern(self, pattern_id: str): return self.agent_repo.delete_collaboration_pattern(pattern_id)

    def get_agent_compute_permissions(self, agent_id: str): return self.agent_repo.get_agent_compute_permissions(agent_id)
    def set_agent_compute_permissions(self, *args, **kwargs): return self.agent_repo.set_agent_compute_permissions(*args, **kwargs)
    def get_or_create_sandbox(self, agent_id: str, sandbox_path: str): return self.agent_repo.get_or_create_sandbox(agent_id, sandbox_path)
    def get_sandbox(self, agent_id: str): return self.agent_repo.get_sandbox(agent_id)
    def list_sandboxes(self): return self.agent_repo.list_sandboxes()
    def update_sandbox_status(self, *args, **kwargs): return self.agent_repo.update_sandbox_status(*args, **kwargs)
    def add_sandbox_audit_log(self, *args, **kwargs): return self.agent_repo.add_sandbox_audit_log(*args, **kwargs)
    def list_sandbox_audit_logs(self, agent_id: str, limit: int = 50): return self.agent_repo.list_sandbox_audit_logs(agent_id, limit=limit)

    def save_learned_skill_proposal(self, proposal: dict): return self.agent_repo.save_learned_skill_proposal(proposal)
    def get_learned_skill_proposal(self, proposal_id: str): return self.agent_repo.get_learned_skill_proposal(proposal_id)
    def list_learned_skill_proposals(self, *args, **kwargs): return self.agent_repo.list_learned_skill_proposals(*args, **kwargs)
    def update_learned_skill_proposal_status(self, *args, **kwargs): return self.agent_repo.update_learned_skill_proposal_status(*args, **kwargs)

    # ─── SESSION & MESSAGE DOMAIN ─────────────────────────────────────────────
    def create_session(self, *args, **kwargs): return self.session_repo.create_session(*args, **kwargs)
    def create_chat_session(self, *args, **kwargs): return self.session_repo.create_chat_session(*args, **kwargs)
    def get_or_create_space_session(self, *args, **kwargs): return self.session_repo.get_or_create_space_session(*args, **kwargs)
    def get_session(self, session_id: str): return self.session_repo.get_session(session_id)
    def get_chat_sessions(self, *args, **kwargs): return self.session_repo.get_chat_sessions(*args, **kwargs)
    def list_sessions(self, profile_name: Optional[str] = None): return self.session_repo.list_sessions(profile_name)
    def get_all_sessions(self, *args, **kwargs): return self.session_repo.get_all_sessions(*args, **kwargs)
    def update_session_metadata(self, *args, **kwargs): return self.session_repo.update_session_metadata(*args, **kwargs)
    def rename_session(self, session_id: str, new_title: str): return self.session_repo.rename_session(session_id, new_title)
    def pin_session(self, session_id: str, is_pinned: bool = True): return self.session_repo.pin_session(session_id, is_pinned)
    def delete_session(self, session_id: str): return self.session_repo.delete_session(session_id)

    def add_message(self, *args, **kwargs): return self.session_repo.add_message(*args, **kwargs)
    def get_session_history(self, session_id: str, limit: Optional[int] = 50): return self.session_repo.get_session_history(session_id, limit=limit)
    def get_messages(self, session_id: str, limit: Optional[int] = None): return self.session_repo.get_session_history(session_id, limit=limit)
    def delete_message(self, message_id: int): return self.session_repo.delete_message(message_id)
    def search_memory(self, query: str): return self.session_repo.search_memory(query)

    def record_session_checkpoint(self, *args, **kwargs): return self.session_repo.record_session_checkpoint(*args, **kwargs)
    def get_session_checkpoints(self, session_id: str): return self.session_repo.get_session_checkpoints(session_id)

    def save_agent_run(self, *args, **kwargs): return self.session_repo.save_agent_run(*args, **kwargs)
    def get_agent_runs(self, *args, **kwargs): return self.session_repo.get_agent_runs(*args, **kwargs)

    def subscribe_slack_thread(self, *args, **kwargs): return self.session_repo.subscribe_slack_thread(*args, **kwargs)
    def get_subscribed_slack_thread(self, *args, **kwargs): return self.session_repo.get_subscribed_slack_thread(*args, **kwargs)
    def unsubscribe_slack_thread(self, *args, **kwargs): return self.session_repo.unsubscribe_slack_thread(*args, **kwargs)
    def list_subscribed_slack_threads(self, *args, **kwargs): return self.session_repo.list_subscribed_slack_threads(*args, **kwargs)

    def create_voice_call(self, *args, **kwargs): return self.session_repo.create_voice_call(*args, **kwargs)
    def get_voice_call(self, call_id: str): return self.session_repo.get_voice_call(call_id)
    def update_voice_call_status(self, *args, **kwargs): return self.session_repo.update_voice_call_status(*args, **kwargs)
    def save_voice_call_receipt(self, *args, **kwargs): return self.session_repo.save_voice_call_receipt(*args, **kwargs)
    def get_voice_call_receipt(self, call_id: str): return self.session_repo.get_voice_call_receipt(call_id)
    def list_voice_calls(self, *args, **kwargs): return self.session_repo.list_voice_calls(*args, **kwargs)

    # ─── LIVING SPACES & PAGES DOMAIN ─────────────────────────────────────────
    def create_space(self, *args, **kwargs): return self.space_repo.create_space(*args, **kwargs)
    def get_spaces(self): return self.space_repo.get_spaces()
    def get_space(self, space_id: str): return self.space_repo.get_space(space_id)
    def update_space(self, space_id: str, **kwargs): return self.space_repo.update_space(space_id, **kwargs)
    def delete_space(self, space_id: str): return self.space_repo.delete_space(space_id)

    def create_page(self, *args, **kwargs): return self.space_repo.create_page(*args, **kwargs)
    def create_space_page(self, *args, **kwargs): return self.space_repo.create_space_page(*args, **kwargs)
    def get_page(self, page_id: str): return self.space_repo.get_page(page_id)
    def get_space_page(self, page_id: str): return self.space_repo.get_space_page(page_id)
    def get_space_pages(self, space_id: str): return self.space_repo.get_space_pages(space_id)
    def list_pages(self, space_id: str): return self.space_repo.list_pages(space_id)
    def update_page(self, page_id: str, **kwargs): return self.space_repo.update_page(page_id, **kwargs)
    def update_space_page(self, *args, **kwargs): return self.space_repo.update_space_page(*args, **kwargs)
    def delete_page(self, page_id: str): return self.space_repo.delete_page(page_id)
    def delete_space_page(self, page_id: str): return self.space_repo.delete_space_page(page_id)


    def save_revision(self, *args, **kwargs): return self.space_repo.save_revision(*args, **kwargs)
    def get_revisions(self, page_id: str): return self.space_repo.get_revisions(page_id)
    def get_page_revisions(self, page_id: str): return self.space_repo.get_page_revisions(page_id)
    def acquire_lock(self, *args, **kwargs): return self.space_repo.acquire_lock(*args, **kwargs)
    def release_lock(self, page_id: str, user_id: str): return self.space_repo.release_lock(page_id, user_id)
    def check_lock(self, page_id: str): return self.space_repo.check_lock(page_id)

    def create_page_review(self, *args, **kwargs): return self.space_repo.create_page_review(*args, **kwargs)
    def get_page_review(self, review_id: str): return self.space_repo.get_page_review(review_id)
    def update_page_review_status(self, *args, **kwargs): return self.space_repo.update_page_review_status(*args, **kwargs)
    def list_page_reviews(self, *args, **kwargs): return self.space_repo.list_page_reviews(*args, **kwargs)

    def upsert_space_chunk(self, *args, **kwargs): return self.space_repo.upsert_space_chunk(*args, **kwargs)
    def delete_chunks_by_page(self, *args, **kwargs): return self.space_repo.delete_chunks_by_page(*args, **kwargs)
    def search_space_chunks_sqlite(self, *args, **kwargs): return self.space_repo.search_space_chunks_sqlite(*args, **kwargs)

    # ─── KANBAN PROJECTS & TASKS DOMAIN ───────────────────────────────────────
    def create_project(self, *args, **kwargs): return self.kanban_repo.create_project(*args, **kwargs)
    def get_projects(self): return self.kanban_repo.get_projects()
    def get_project(self, project_id: int): return self.kanban_repo.get_project(project_id)
    def update_project(self, project_id: int, **kwargs): return self.kanban_repo.update_project(project_id, **kwargs)
    def delete_project(self, project_id: int): return self.kanban_repo.delete_project(project_id)

    def create_category(self, *args, **kwargs): return self.kanban_repo.create_category(*args, **kwargs)
    def get_categories(self, project_id: Optional[int] = None): return self.kanban_repo.get_categories(project_id)

    def create_project_phase(self, *args, **kwargs): return self.kanban_repo.create_project_phase(*args, **kwargs)
    def get_project_phases(self, project_id: int): return self.kanban_repo.get_project_phases(project_id)
    def create_project_feature(self, *args, **kwargs): return self.kanban_repo.create_project_feature(*args, **kwargs)
    def get_project_features(self, project_id: int, phase_id: Optional[int] = None): return self.kanban_repo.get_project_features(project_id, phase_id)

    def add_task(self, *args, **kwargs): return self.kanban_repo.add_task(*args, **kwargs)
    def add_kanban_task(self, *args, **kwargs): return self.kanban_repo.add_kanban_task(*args, **kwargs)
    def create_task(self, *args, **kwargs): return self.kanban_repo.create_task(*args, **kwargs)
    def update_task(self, task_id: int, **kwargs): return self.kanban_repo.update_task(task_id, **kwargs)
    def update_task_status(self, *args, **kwargs): return self.kanban_repo.update_task_status(*args, **kwargs)
    def get_tasks_by_status(self, *args, **kwargs): return self.kanban_repo.get_tasks_by_status(*args, **kwargs)
    def get_kanban_tasks(self, status: Optional[str] = None): return self.kanban_repo.get_kanban_tasks(status)
    def get_tasks(self, *args, **kwargs): return self.kanban_repo.get_tasks(*args, **kwargs)
    def list_tasks(self, *args, **kwargs): return self.kanban_repo.list_tasks(*args, **kwargs)
    def get_task(self, task_id: int): return self.kanban_repo.get_task(task_id)
    def get_task_by_id(self, task_id: int): return self.kanban_repo.get_task(task_id)
    def delete_task(self, task_id: int): return self.kanban_repo.delete_task(task_id)
    def add_task_activity(self, *args, **kwargs): return self.kanban_repo.add_task_activity(*args, **kwargs)
    def add_task_activity_log(self, *args, **kwargs): return self.kanban_repo.add_task_activity_log(*args, **kwargs)
    def get_task_activity_logs(self, task_id: int): return self.kanban_repo.get_task_activity_logs(task_id)
    def get_task_activities(self, task_id: int): return self.kanban_repo.get_task_activity_logs(task_id)
    def update_task_refinement(self, *args, **kwargs): return self.kanban_repo.update_task_refinement(*args, **kwargs)

    # ─── AUTOMATION, CRON & WORKFLOW DOMAIN ───────────────────────────────────
    def add_cron_task(self, *args, **kwargs): return self.automation_repo.add_cron_task(*args, **kwargs)
    def update_cron_task(self, *args, **kwargs): return self.automation_repo.update_cron_task(*args, **kwargs)
    def get_cron_task(self, task_id: int): return self.automation_repo.get_cron_task(task_id)
    def get_all_cron_tasks(self): return self.automation_repo.get_all_cron_tasks()
    def update_cron_task_status(self, task_id: int, status: str): return self.automation_repo.update_cron_task_status(task_id, status)
    def delete_cron_task(self, task_id: int): return self.automation_repo.delete_cron_task(task_id)
    def increment_cron_task_runs(self, task_id: int): return self.automation_repo.increment_cron_task_runs(task_id)
    def increment_cron_failure(self, *args, **kwargs): return self.automation_repo.increment_cron_failure(*args, **kwargs)
    def reset_cron_failure(self, *args, **kwargs): return self.automation_repo.reset_cron_failure(*args, **kwargs)
    def recover_zombie_runs(self, timeout_seconds: int = 600): return self.automation_repo.recover_zombie_runs(timeout_seconds)

    def add_cron_run(self, *args, **kwargs): return self.automation_repo.add_cron_run(*args, **kwargs)
    def append_cron_run_log(self, run_id: str, log_chunk: str): return self.automation_repo.append_cron_run_log(run_id, log_chunk)
    def update_cron_run_status(self, run_id: str, status: str): return self.automation_repo.update_cron_run_status(run_id, status)
    def cancel_running_cron_runs(self, cron_task_id: int): return self.automation_repo.cancel_running_cron_runs(cron_task_id)
    def delete_cron_run(self, run_id: str): return self.automation_repo.delete_cron_run(run_id)
    def get_cron_runs(self, *args, **kwargs): return self.automation_repo.get_cron_runs(*args, **kwargs)
    def get_cron_run_by_id(self, run_id: str): return self.automation_repo.get_cron_run_by_id(run_id)

    def log_dag_run(self, *args, **kwargs): return self.automation_repo.log_dag_run(*args, **kwargs)
    def log_dag_node(self, *args, **kwargs): return self.automation_repo.log_dag_node(*args, **kwargs)
    def get_workflow(self, crew_id: str): return self.automation_repo.get_workflow(crew_id)
    def get_all_workflows(self): return self.automation_repo.get_all_workflows()
    def get_workflows(self): return self.automation_repo.get_workflows()
    def save_workflow(self, *args, **kwargs): return self.automation_repo.save_workflow(*args, **kwargs)
    def delete_workflow(self, crew_id: str): return self.automation_repo.delete_workflow(crew_id)
    def update_workflow_node_status(self, *args, **kwargs): return self.automation_repo.update_workflow_node_status(*args, **kwargs)
    def batch_update_workflow_node_status(self, *args, **kwargs): return self.automation_repo.batch_update_workflow_node_status(*args, **kwargs)
    def get_workflow_results(self, *args, **kwargs): return self.automation_repo.get_workflow_results(*args, **kwargs)
    def ensure_workflow_schedule_columns(self): return self.automation_repo.ensure_workflow_schedule_columns()
    def update_workflow_schedule(self, *args, **kwargs): return self.automation_repo.update_workflow_schedule(*args, **kwargs)
    def toggle_workflow_schedule(self, *args, **kwargs): return self.automation_repo.toggle_workflow_schedule(*args, **kwargs)
    def get_scheduled_workflows(self): return self.automation_repo.get_scheduled_workflows()
    def update_workflow_next_run(self, *args, **kwargs): return self.automation_repo.update_workflow_next_run(*args, **kwargs)

    # ─── KNOWLEDGE & USER PROFILES DOMAIN ─────────────────────────────────────
    def save_knowledge(self, *args, **kwargs): return self.knowledge_repo.save_knowledge(*args, **kwargs)
    def query_knowledge(self, *args, **kwargs): return self.knowledge_repo.query_knowledge(*args, **kwargs)
    def delete_knowledge(self, key: str): return self.knowledge_repo.delete_knowledge(key)

    def save_smart_note(self, *args, **kwargs): return self.knowledge_repo.save_smart_note(*args, **kwargs)
    def create_smart_note(self, *args, **kwargs): return self.knowledge_repo.create_smart_note(*args, **kwargs)
    def update_smart_note(self, *args, **kwargs): return self.knowledge_repo.update_smart_note(*args, **kwargs)
    def get_smart_note(self, note_id: str): return self.knowledge_repo.get_smart_note(note_id)
    def get_smart_notes(self): return self.knowledge_repo.get_smart_notes()
    def delete_smart_note(self, note_id: str): return self.knowledge_repo.delete_smart_note(note_id)

    def get_user_profile(self, user_id: str = "default"): return self.knowledge_repo.get_user_profile(user_id)
    def set_user_profile(self, user_id: str, key: str, value: str): return self.knowledge_repo.set_user_profile(user_id, key, value)

    # ─── MCP & CHANNELS DOMAIN ────────────────────────────────────────────────
    def add_mcp_server(self, name: str, command: str, args: str = "", env_vars: str = "") -> int:
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO mcp_servers (name, command, args, env_vars) VALUES (?, ?, ?, ?)", (name, command, args, env_vars))
            return cursor.lastrowid

    def get_all_mcp_servers(self) -> List[Dict[str, Any]]:
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM mcp_servers ORDER BY created_at DESC")
            return [dict(row) for row in cursor.fetchall()]

    def update_mcp_server_status(self, mcp_id: int, status: str):
        with self.connection_scope() as conn:
            conn.execute("UPDATE mcp_servers SET status = ? WHERE id = ?", (status, mcp_id))

    def delete_mcp_server(self, mcp_id: int):
        with self.connection_scope() as conn:
            conn.execute("DELETE FROM mcp_servers WHERE id = ?", (mcp_id,))

    def add_channel(self, platform: str, bot_token: str = "", webhook_url: str = "") -> int:
        from src.safety.crypto import encrypt_secret
        enc_token = encrypt_secret(bot_token)
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO channels (platform, bot_token, webhook_url) VALUES (?, ?, ?)", (platform, enc_token, webhook_url))
            return cursor.lastrowid

    def get_all_channels(self) -> List[Dict[str, Any]]:
        from src.safety.crypto import decrypt_secret
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM channels ORDER BY created_at DESC")
            raw_results = [dict(row) for row in cursor.fetchall()]
            for r in raw_results:
                if r.get("bot_token"):
                    r["bot_token"] = decrypt_secret(r["bot_token"])
            return raw_results

    def get_channel_config(self, platform: str) -> Optional[Dict[str, Any]]:
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM channels WHERE platform = ? AND status = "active"', (platform,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def update_channel_status(self, chan_id: int, status: str):
        with self.connection_scope() as conn:
            conn.execute("UPDATE channels SET status = ? WHERE id = ?", (status, chan_id))

    def delete_channel(self, chan_id: int):
        with self.connection_scope() as conn:
            conn.execute("DELETE FROM channels WHERE id = ?", (chan_id,))

    # ─── USER & AUTH DOMAIN ───────────────────────────────────────────────────
    def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_all_users(self) -> List[Dict[str, Any]]:
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users ORDER BY id ASC")
            return [dict(row) for row in cursor.fetchall()]

    def create_user(
        self,
        username: str,
        hashed_password: str,
        full_name: str = "",
        role: str = "developer",
        is_active: int = 1,
    ) -> int:
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (username, hashed_password, full_name, role, is_active) VALUES (?, ?, ?, ?, ?)",
                (username, hashed_password, full_name, role, is_active),
            )
            return cursor.lastrowid


# Global singleton instance (lazy-initialized to avoid DB I/O at import time)
memory_db = MemoryDB(lazy=True)
