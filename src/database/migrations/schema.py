"""
Database Schema Migrations & DDL Initializer
Centralizes all SQLite table definitions, alters, indices, and baseline seed data.
"""
import os
import json
import glob
import logging
import sqlite3
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)


SCHEMA_VERSION = 1


def _record_schema_version(cursor: sqlite3.Cursor, version: int = SCHEMA_VERSION, name: str = "baseline_schema") -> None:
    """Records applied schema version in schema_migrations as the single source of truth."""
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            applied_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute(
        "INSERT OR IGNORE INTO schema_migrations (version, name) VALUES (?, ?)",
        (version, name),
    )


def init_all_tables(conn: sqlite3.Connection):
    """
    Initializes all tables, indices, dynamic column migrations,
    and baseline seed data on the provided SQLite connection.
    """
    cursor = conn.cursor()
    _record_schema_version(cursor, SCHEMA_VERSION, "baseline_schema")

    # 1. Sessions & Messages
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            profile_name TEXT DEFAULT 'default',
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # FTS5 virtual table for full-text search
    try:
        cursor.execute('''
            CREATE VIRTUAL TABLE IF NOT EXISTS sessions_fts USING fts5(
                session_id, role, content, content='sessions', content_rowid='id'
            )
        ''')
        cursor.execute('''
            CREATE TRIGGER IF NOT EXISTS sessions_ai AFTER INSERT ON sessions BEGIN
                INSERT INTO sessions_fts(rowid, session_id, role, content)
                VALUES (new.id, new.session_id, new.role, new.content);
            END;
        ''')
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_session_metadata (
            session_id TEXT PRIMARY KEY,
            profile_name TEXT DEFAULT 'default',
            title TEXT,
            space_id TEXT DEFAULT NULL,
            page_id TEXT DEFAULT NULL,
            is_pinned INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Performance indices for Chat Sessions & Metadata
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_profile_lower ON sessions(LOWER(profile_name))')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_sess_role_ts ON sessions(session_id, role, timestamp)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_session_id ON sessions(session_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_id_asc ON sessions(session_id, id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_chat_meta_profile_lower ON chat_session_metadata(LOWER(profile_name))')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_chat_meta_updated ON chat_session_metadata(updated_at DESC)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_chat_meta_space_id ON chat_session_metadata(space_id)')

    # Token usage
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS token_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            model TEXT,
            prompt_tokens INTEGER DEFAULT 0,
            completion_tokens INTEGER DEFAULT 0,
            total_tokens INTEGER DEFAULT 0,
            cost REAL DEFAULT 0.0,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 2. Agent Profiles & Digital Workforce
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS agent_profiles (
            name TEXT PRIMARY KEY,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            gateway_status TEXT DEFAULT 'off',
            is_active INTEGER DEFAULT 0,
            soul_content TEXT,
            color TEXT DEFAULT '#388bfd',
            api_key TEXT DEFAULT '',
            base_url TEXT DEFAULT '',
            llm_timeout INTEGER DEFAULT 15,
            max_iterations INTEGER DEFAULT NULL,
            auto_resume INTEGER DEFAULT NULL,
            max_auto_resumes INTEGER DEFAULT NULL,
            soul_backup TEXT DEFAULT NULL,
            is_chat_enabled INTEGER DEFAULT 1
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ai_employees (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            avatar TEXT DEFAULT '🤖',
            role_title TEXT NOT NULL,
            department TEXT NOT NULL DEFAULT 'Engineering',
            reports_to TEXT DEFAULT NULL,
            is_human INTEGER DEFAULT 0,
            soul_markdown TEXT DEFAULT '',
            input_expectation TEXT DEFAULT '',
            output_standards TEXT DEFAULT '',
            allowed_tools TEXT DEFAULT '[]',
            allowed_skills TEXT DEFAULT '[]',
            execution_mode TEXT DEFAULT 'SANDBOX_WRITE',
            llm_provider TEXT DEFAULT 'OpenRouter',
            model TEXT DEFAULT 'deepseek/deepseek-v4-flash',
            fallback_model TEXT DEFAULT '',
            temperature REAL DEFAULT 0.2,
            max_iterations INTEGER DEFAULT 8,
            token_budget_per_task INTEGER DEFAULT 50000,
            require_human_approval INTEGER DEFAULT 0,
            is_chat_enabled INTEGER DEFAULT 1,
            llm_timeout INTEGER DEFAULT 15,
            auto_resume INTEGER DEFAULT NULL,
            max_auto_resumes INTEGER DEFAULT NULL,
            responsibilities TEXT DEFAULT '[]',
            non_goals TEXT DEFAULT '[]',
            working_state_files TEXT DEFAULT '[]',
            user_prefs TEXT DEFAULT '{}',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employee_routines (
            id TEXT PRIMARY KEY,
            employee_id TEXT NOT NULL,
            routine_name TEXT NOT NULL,
            cron_expression TEXT NOT NULL,
            action_type TEXT DEFAULT 'prompt',
            action_payload TEXT DEFAULT '{}',
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS collaboration_patterns (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            category TEXT DEFAULT 'Development',
            graph_definition_json TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 3. Kanban Projects, Categories & Tasks
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS kanban_projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            lead_agent_id TEXT DEFAULT 'emp_lead_pm',
            current_phase_id INTEGER DEFAULT NULL,
            status TEXT DEFAULT 'ACTIVE',
            category TEXT DEFAULT 'company',
            color TEXT DEFAULT '#388bfd',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS kanban_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            name TEXT NOT NULL,
            color TEXT DEFAULT '#388bfd',
            order_index INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(project_id) REFERENCES kanban_projects(id) ON DELETE CASCADE
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS project_phases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            order_index INTEGER DEFAULT 0,
            status TEXT DEFAULT 'LOCKED',
            gate_type TEXT DEFAULT 'AUTO_ADVANCE',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS project_features (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            phase_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            pattern_id TEXT DEFAULT NULL,
            status TEXT DEFAULT 'active',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS kanban_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            parent_id INTEGER,
            project_id INTEGER,
            category_id INTEGER,
            phase_id INTEGER DEFAULT NULL,
            feature_id INTEGER DEFAULT NULL,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'todo',
            priority TEXT DEFAULT 'medium',
            assignee TEXT DEFAULT '',
            assignee_id TEXT DEFAULT 'emp_lead_pm',
            assigned_agent TEXT,
            reviewer_id TEXT DEFAULT 'emp_human',
            is_human_task INTEGER DEFAULT 0,
            blocked_by_task_ids TEXT DEFAULT '[]',
            skills TEXT,
            agent_profile TEXT DEFAULT '',
            workflow_inputs TEXT,
            input_artifact_path TEXT DEFAULT NULL,
            input_artifact_paths TEXT DEFAULT '[]',
            output_artifact_path TEXT DEFAULT NULL,
            output_artifact_type TEXT DEFAULT 'file',
            user_refined_artifact_path TEXT DEFAULT NULL,
            loop_count INTEGER DEFAULT 0,
            max_loops INTEGER DEFAULT 3,
            node_type TEXT DEFAULT 'WORKER',
            retry_count INTEGER DEFAULT 0,
            max_retry_loops INTEGER DEFAULT 3,
            review_target_task_id INTEGER DEFAULT NULL,
            on_fail_action TEXT DEFAULT 'RETRY_TARGET',
            execution_id TEXT DEFAULT NULL,
            locked_at DATETIME DEFAULT NULL,
            checklist TEXT,
            autopilot INTEGER DEFAULT 0,
            result TEXT,
            due_date TIMESTAMP,
            order_index INTEGER DEFAULT 0,
            crew_id TEXT DEFAULT NULL,
            goal_id TEXT DEFAULT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(project_id) REFERENCES kanban_projects(id) ON DELETE CASCADE,
            FOREIGN KEY(category_id) REFERENCES kanban_categories(id) ON DELETE SET NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS task_activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            author_id TEXT NOT NULL,
            author_name TEXT NOT NULL,
            activity_type TEXT NOT NULL,
            content TEXT NOT NULL,
            metadata_json TEXT DEFAULT '{}',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 4. Automation: Cron Tasks, Cron Runs, Workflows & Nodes
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cron_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cron_expression TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            script_path TEXT,
            skills TEXT,
            status TEXT DEFAULT 'active',
            deliver_to TEXT DEFAULT 'Local',
            agent_profile TEXT DEFAULT NULL,
            no_agent INTEGER DEFAULT 0,
            max_runs INTEGER DEFAULT NULL,
            run_count INTEGER DEFAULT 0,
            schedule_kind TEXT DEFAULT 'cron',
            schedule_interval_minutes INTEGER DEFAULT NULL,
            schedule_run_at TEXT DEFAULT NULL,
            disabled_after_failures INTEGER DEFAULT 5,
            consecutive_failures INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        INSERT OR IGNORE INTO cron_tasks (id, cron_expression, title, description)
        VALUES (0, '* * * * *', 'DAG Workflows', 'System runner for DAG workflows')
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cron_runs (
            id TEXT PRIMARY KEY,
            cron_task_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            log_output TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            completed_at DATETIME,
            FOREIGN KEY(cron_task_id) REFERENCES cron_tasks(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cron_nodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL,
            node_id TEXT NOT NULL,
            status TEXT NOT NULL,
            output TEXT,
            duration_ms INTEGER,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(run_id) REFERENCES cron_runs(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS workflows (
            id TEXT PRIMARY KEY,
            crew_id TEXT NOT NULL,
            name TEXT,
            tasks TEXT NOT NULL,
            edges TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            trigger_type TEXT DEFAULT 'manual',
            cron_expression TEXT DEFAULT NULL,
            schedule_kind TEXT DEFAULT 'cron',
            schedule_interval_minutes INTEGER DEFAULT NULL,
            schedule_status TEXT DEFAULT 'paused',
            next_run_at TEXT DEFAULT NULL,
            last_run_at TEXT DEFAULT NULL,
            deliver_to TEXT DEFAULT 'local',
            delivery_target TEXT DEFAULT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS workflow_nodes (
            id TEXT PRIMARY KEY,
            workflow_id TEXT,
            node_id TEXT,
            node_type TEXT,
            config TEXT DEFAULT '{}',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS workflow_node_results (
            crew_id TEXT NOT NULL,
            node_id TEXT NOT NULL,
            run_id TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL,
            result TEXT,
            node_type TEXT,
            duration_ms INTEGER,
            steps TEXT,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (crew_id, node_id, run_id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS workflow_approvals (
            id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL,
            crew_id TEXT NOT NULL,
            node_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            prompt_message TEXT,
            decision TEXT,
            feedback TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            resolved_at DATETIME
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS workflow_checkpoints (
            id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL,
            crew_id TEXT NOT NULL,
            node_id TEXT NOT NULL,
            state_json TEXT,
            node_results_json TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_workflow_checkpoints_run ON workflow_checkpoints(run_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_workflow_checkpoints_crew ON workflow_checkpoints(crew_id)')

    # 5. Living Spaces, Pages, Revisions & Locks
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS spaces (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            icon TEXT DEFAULT 'folder',
            color TEXT DEFAULT '#0969da',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS space_pages (
            id TEXT PRIMARY KEY,
            space_id TEXT NOT NULL,
            parent_id TEXT DEFAULT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            revision INTEGER NOT NULL DEFAULT 1,
            order_index INTEGER DEFAULT 0,
            created_by TEXT DEFAULT 'user',
            updated_by TEXT DEFAULT 'user',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (space_id) REFERENCES spaces (id) ON DELETE CASCADE
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_space_pages_space_id ON space_pages (space_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_space_pages_parent_id ON space_pages (parent_id)')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS space_page_revisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            page_id TEXT NOT NULL,
            revision INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            changed_by TEXT DEFAULT 'user',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (page_id) REFERENCES space_pages (id) ON DELETE CASCADE
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_page_revisions_page_id ON space_page_revisions (page_id)')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS space_page_locks (
            page_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            user_name TEXT DEFAULT '',
            acquired_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP NOT NULL,
            FOREIGN KEY(page_id) REFERENCES space_pages(id) ON DELETE CASCADE
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS space_page_chunks (
            id TEXT PRIMARY KEY,
            page_id TEXT NOT NULL,
            space_id TEXT NOT NULL,
            chunk_index INTEGER NOT NULL,
            title TEXT DEFAULT '',
            content TEXT NOT NULL,
            header_path TEXT DEFAULT '',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (page_id) REFERENCES space_pages (id) ON DELETE CASCADE
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_space_chunks_page_id ON space_page_chunks (page_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_space_chunks_space_id ON space_page_chunks (space_id)')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS page_reviews (
            id TEXT PRIMARY KEY,
            space_id TEXT NOT NULL,
            page_id TEXT DEFAULT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            notes TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'pending',
            rejection_reason TEXT DEFAULT '',
            created_by TEXT DEFAULT 'ai_agent',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            reviewed_at DATETIME DEFAULT NULL,
            FOREIGN KEY (space_id) REFERENCES spaces (id) ON DELETE CASCADE
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_page_reviews_status ON page_reviews (status)')

    # 6. Knowledge, Smart Notes & Graph
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS knowledge (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            value TEXT NOT NULL,
            category TEXT DEFAULT 'general',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS smart_notes (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            content TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS knowledge_graph_nodes (
            id TEXT PRIMARY KEY,
            label TEXT NOT NULL,
            properties TEXT DEFAULT '{}',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 7. System, Users, Tools & Integrations
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS mcp_servers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            command TEXT NOT NULL,
            args TEXT,
            env_vars TEXT,
            status TEXT DEFAULT 'active',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS channels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT NOT NULL,
            bot_token TEXT,
            webhook_url TEXT,
            status TEXT DEFAULT 'inactive',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS session_checkpoints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            turn_id TEXT,
            step_index INTEGER DEFAULT 0,
            action_tool TEXT,
            action_input TEXT,
            observation TEXT,
            file_path TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_session_checkpoints_sid ON session_checkpoints(session_id)')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            token_count INTEGER DEFAULT 0,
            request_count INTEGER DEFAULT 0,
            api_latency REAL DEFAULT 0.0
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, key)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            hashed_password TEXT NOT NULL,
            full_name TEXT DEFAULT '',
            role TEXT NOT NULL DEFAULT 'developer',
            is_active INTEGER DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS agent_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL UNIQUE,
            session_id TEXT NOT NULL,
            profile_name TEXT DEFAULT 'default',
            prompt TEXT NOT NULL,
            output TEXT,
            steps_json TEXT DEFAULT '[]',
            status TEXT DEFAULT 'success',
            latency_ms REAL DEFAULT 0,
            model TEXT DEFAULT '',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS slack_subscribed_threads (
            channel_id TEXT NOT NULL,
            thread_ts TEXT NOT NULL,
            session_id TEXT NOT NULL,
            assigned_employee TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (channel_id, thread_ts)
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_slack_threads_channel ON slack_subscribed_threads (channel_id)')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS voice_calls (
            id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            agent_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'initiated',
            started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            ended_at DATETIME,
            duration_seconds INTEGER DEFAULT 0,
            transcript TEXT DEFAULT '',
            error TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_voice_calls_session ON voice_calls (session_id)')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS voice_call_receipts (
            id TEXT PRIMARY KEY,
            call_id TEXT NOT NULL UNIQUE,
            session_id TEXT NOT NULL,
            agent_id TEXT NOT NULL,
            duration_seconds INTEGER DEFAULT 0,
            summary TEXT NOT NULL,
            confirmed_decisions TEXT DEFAULT '[]',
            action_items TEXT DEFAULT '[]',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (call_id) REFERENCES voice_calls(id) ON DELETE CASCADE
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_voice_receipts_session ON voice_call_receipts (session_id)')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS agent_compute_permissions (
            agent_id TEXT PRIMARY KEY,
            enabled INTEGER NOT NULL DEFAULT 1,
            allow_browser INTEGER NOT NULL DEFAULT 1,
            allow_files INTEGER NOT NULL DEFAULT 1,
            allow_shell INTEGER NOT NULL DEFAULT 0,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS agent_sandboxes (
            agent_id TEXT PRIMARY KEY,
            sandbox_path TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'IDLE',
            takeover_by TEXT,
            takeover_started_at DATETIME,
            last_handover_note TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sandbox_audit_logs (
            id TEXT PRIMARY KEY,
            agent_id TEXT NOT NULL,
            actor_type TEXT NOT NULL,
            action_type TEXT NOT NULL,
            detail TEXT NOT NULL,
            result TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sandbox_logs_agent ON sandbox_audit_logs(agent_id, created_at)')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS learned_skills_proposals (
            id TEXT PRIMARY KEY,
            skill_name TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'workflow',
            description TEXT NOT NULL,
            draft_file_path TEXT NOT NULL,
            source_session_ids TEXT DEFAULT '[]',
            confidence_score REAL DEFAULT 0.8,
            status TEXT NOT NULL DEFAULT 'PROPOSED',
            review_note TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            reviewed_at DATETIME
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_learned_skills_status ON learned_skills_proposals(status)')

    # --- DYNAMIC COLUMN MIGRATIONS (ALTER TABLE IF NOT EXISTS) ---
    def _safe_add_column(table: str, column: str, col_type: str):
        try:
            cursor.execute(f"PRAGMA table_info({table})")
            existing = [r[1] for r in cursor.fetchall()]
            if column not in existing:
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")
        except Exception as _exc:
            logger.debug(f"Suppressed exception in schema.py: {_exc}")

    _safe_add_column("chat_session_metadata", "profile_name", "TEXT DEFAULT 'default'")
    _safe_add_column("chat_session_metadata", "space_id", "TEXT DEFAULT NULL")
    _safe_add_column("chat_session_metadata", "page_id", "TEXT DEFAULT NULL")
    _safe_add_column("sessions", "profile_name", "TEXT DEFAULT 'default'")
    _safe_add_column("sessions", "thoughts", "TEXT")
    _safe_add_column("sessions", "tool_calls", "TEXT")
    _safe_add_column("sessions", "citations", "TEXT")
    _safe_add_column("sessions", "token_count", "INTEGER DEFAULT 0")

    _safe_add_column("cron_tasks", "script_path", "TEXT")
    _safe_add_column("cron_tasks", "skills", "TEXT")
    _safe_add_column("cron_tasks", "status", "TEXT DEFAULT 'active'")
    _safe_add_column("cron_tasks", "deliver_to", "TEXT DEFAULT 'Local'")
    _safe_add_column("cron_tasks", "agent_profile", "TEXT DEFAULT NULL")
    _safe_add_column("cron_tasks", "no_agent", "INTEGER DEFAULT 0")
    _safe_add_column("cron_tasks", "max_runs", "INTEGER DEFAULT NULL")
    _safe_add_column("cron_tasks", "run_count", "INTEGER DEFAULT 0")
    _safe_add_column("cron_tasks", "schedule_kind", "TEXT DEFAULT 'cron'")
    _safe_add_column("cron_tasks", "schedule_interval_minutes", "INTEGER DEFAULT NULL")
    _safe_add_column("cron_tasks", "schedule_run_at", "TEXT DEFAULT NULL")

    _safe_add_column("agent_profiles", "color", "TEXT DEFAULT '#388bfd'")
    _safe_add_column("agent_profiles", "api_key", "TEXT DEFAULT ''")
    _safe_add_column("agent_profiles", "base_url", "TEXT DEFAULT ''")
    _safe_add_column("agent_profiles", "llm_timeout", "INTEGER DEFAULT 15")
    _safe_add_column("agent_profiles", "max_iterations", "INTEGER DEFAULT NULL")
    _safe_add_column("agent_profiles", "auto_resume", "INTEGER DEFAULT NULL")
    _safe_add_column("agent_profiles", "max_auto_resumes", "INTEGER DEFAULT NULL")
    _safe_add_column("agent_profiles", "soul_backup", "TEXT DEFAULT NULL")
    _safe_add_column("agent_profiles", "is_chat_enabled", "INTEGER DEFAULT 1")
    _safe_add_column("agent_profiles", "fallback_model", "TEXT DEFAULT ''")
    _safe_add_column("agent_profiles", "fallback_provider", "TEXT DEFAULT ''")
    _safe_add_column("agent_profiles", "fallback_base_url", "TEXT DEFAULT ''")
    _safe_add_column("agent_profiles", "fallback_api_key", "TEXT DEFAULT ''")

    _safe_add_column("ai_employees", "is_chat_enabled", "INTEGER DEFAULT 1")
    _safe_add_column("ai_employees", "llm_timeout", "INTEGER DEFAULT 15")
    _safe_add_column("ai_employees", "auto_resume", "INTEGER DEFAULT NULL")
    _safe_add_column("ai_employees", "max_auto_resumes", "INTEGER DEFAULT NULL")
    _safe_add_column("ai_employees", "fallback_provider", "TEXT DEFAULT ''")
    _safe_add_column("ai_employees", "fallback_base_url", "TEXT DEFAULT ''")
    _safe_add_column("ai_employees", "fallback_api_key", "TEXT DEFAULT ''")
    _safe_add_column("ai_employees", "responsibilities", "TEXT DEFAULT '[]'")
    _safe_add_column("ai_employees", "non_goals", "TEXT DEFAULT '[]'")
    _safe_add_column("ai_employees", "working_state_files", "TEXT DEFAULT '[]'")
    _safe_add_column("ai_employees", "user_prefs", "TEXT DEFAULT '{}'")

    _safe_add_column("workflows", "name", "TEXT")
    _safe_add_column("workflow_node_results", "node_type", "TEXT")
    _safe_add_column("workflow_node_results", "duration_ms", "INTEGER")
    _safe_add_column("workflow_node_results", "steps", "TEXT")
    _safe_add_column("workflow_node_results", "run_id", "TEXT DEFAULT ''")

    # Ensure workflow_node_results has composite PK (crew_id, node_id, run_id)
    try:
        cursor.execute("PRAGMA table_info(workflow_node_results)")
        _wnr_cols = cursor.fetchall()
        _rid_col = next((c for c in _wnr_cols if c[1] == "run_id"), None)
        if _rid_col and _rid_col[5] == 0:  # pk index is 0 => not in composite PK
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS workflow_node_results_v2 (
                    crew_id TEXT NOT NULL,
                    node_id TEXT NOT NULL,
                    run_id TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL,
                    result TEXT,
                    node_type TEXT,
                    duration_ms INTEGER,
                    steps TEXT,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (crew_id, node_id, run_id)
                )
            ''')
            cursor.execute('''
                INSERT OR IGNORE INTO workflow_node_results_v2 (crew_id, node_id, run_id, status, result, node_type, duration_ms, steps, updated_at)
                SELECT crew_id, node_id, COALESCE(run_id, ''), status, result, node_type, duration_ms, steps, updated_at FROM workflow_node_results
            ''')
            cursor.execute("DROP TABLE workflow_node_results")
            cursor.execute("ALTER TABLE workflow_node_results_v2 RENAME TO workflow_node_results")
    except Exception as _mig_err:
        logger.warning(f"[Schema] workflow_node_results_v2 migration skipped: {_mig_err}")

    _safe_add_column("kanban_projects", "category", "TEXT DEFAULT 'company'")
    _safe_add_column("kanban_tasks", "skills", "TEXT")
    _safe_add_column("kanban_tasks", "project_id", "INTEGER")
    _safe_add_column("kanban_tasks", "category_id", "INTEGER")
    _safe_add_column("kanban_tasks", "checklist", "TEXT")
    _safe_add_column("kanban_tasks", "autopilot", "INTEGER DEFAULT 0")
    _safe_add_column("kanban_tasks", "workflow_inputs", "TEXT")
    _safe_add_column("kanban_tasks", "result", "TEXT")
    _safe_add_column("kanban_tasks", "priority", "TEXT DEFAULT 'medium'")
    _safe_add_column("kanban_tasks", "order_index", "INTEGER DEFAULT 0")
    _safe_add_column("kanban_tasks", "phase_id", "INTEGER DEFAULT NULL")
    _safe_add_column("kanban_tasks", "feature_id", "INTEGER DEFAULT NULL")
    _safe_add_column("kanban_tasks", "assignee_id", "TEXT DEFAULT 'emp_lead_pm'")
    _safe_add_column("kanban_tasks", "reviewer_id", "TEXT DEFAULT 'emp_human'")
    _safe_add_column("kanban_tasks", "is_human_task", "INTEGER DEFAULT 0")
    _safe_add_column("kanban_tasks", "blocked_by_task_ids", "TEXT DEFAULT '[]'")
    _safe_add_column("kanban_tasks", "input_artifact_path", "TEXT DEFAULT NULL")
    _safe_add_column("kanban_tasks", "input_artifact_paths", "TEXT DEFAULT '[]'")
    _safe_add_column("kanban_tasks", "output_artifact_path", "TEXT DEFAULT NULL")
    _safe_add_column("kanban_tasks", "output_artifact_type", "TEXT DEFAULT 'file'")
    _safe_add_column("kanban_tasks", "user_refined_artifact_path", "TEXT DEFAULT NULL")
    _safe_add_column("kanban_tasks", "loop_count", "INTEGER DEFAULT 0")
    _safe_add_column("kanban_tasks", "max_loops", "INTEGER DEFAULT 3")
    _safe_add_column("kanban_tasks", "node_type", "TEXT DEFAULT 'WORKER'")
    _safe_add_column("kanban_tasks", "retry_count", "INTEGER DEFAULT 0")
    _safe_add_column("kanban_tasks", "max_retry_loops", "INTEGER DEFAULT 3")
    _safe_add_column("kanban_tasks", "review_target_task_id", "INTEGER DEFAULT NULL")
    _safe_add_column("kanban_tasks", "on_fail_action", "TEXT DEFAULT 'RETRY_TARGET'")
    _safe_add_column("kanban_tasks", "execution_id", "TEXT DEFAULT NULL")
    _safe_add_column("kanban_tasks", "locked_at", "DATETIME DEFAULT NULL")

    _safe_add_column("space_pages", "created_by", "TEXT DEFAULT 'user'")
    _safe_add_column("space_pages", "updated_by", "TEXT DEFAULT 'user'")
    _safe_add_column("space_pages", "order_index", "INTEGER DEFAULT 0")
    _safe_add_column("space_pages", "file_relative_path", "TEXT DEFAULT NULL")
    _safe_add_column("space_pages", "content_hash", "TEXT DEFAULT NULL")

    _safe_add_column("spaces", "mount_path", "TEXT DEFAULT NULL")
    _safe_add_column("spaces", "sync_mode", "TEXT DEFAULT 'db_master'")
    _safe_add_column("spaces", "last_synced_at", "DATETIME DEFAULT NULL")

    # --- BASELINE SEEDS ---
    # 1. Default Admin User
    try:
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            from src.safety.auth import hash_password
            default_admin_pw = os.getenv("ADMIN_PASSWORD", "admin123")
            cursor.execute('''
                INSERT INTO users (username, hashed_password, full_name, role, is_active)
                VALUES ('admin', ?, 'System Administrator', 'admin', 1)
            ''', (hash_password(default_admin_pw),))
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")

    # 2. Default Profile
    try:
        cursor.execute("SELECT COUNT(*) FROM agent_profiles")
        if cursor.fetchone()[0] == 0:
            default_provider = os.getenv("LLM_PROVIDER_NAME", "OpenRouter")
            default_model = os.getenv("LLM_MODEL", "openrouter/owl-alpha")
            soul_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "memory_layers", "SOUL.md")
            default_soul = ""
            if os.path.exists(soul_path):
                try:
                    with open(soul_path, "r", encoding="utf-8") as sf:
                        default_soul = sf.read().strip()
                except Exception as _exc:
                    logger.debug(f"Suppressed exception in schema.py: {_exc}")
            cursor.execute('''
                INSERT INTO agent_profiles (name, provider, model, gateway_status, is_active, soul_content, is_chat_enabled)
                VALUES ('default', ?, ?, 'off', 1, ?, 1)
            ''', (default_provider, default_model, default_soul))
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")

    # 3. Default Living Space
    try:
        cursor.execute("SELECT COUNT(*) FROM spaces")
        if cursor.fetchone()[0] == 0:
            cursor.execute('''
                INSERT INTO spaces (id, name, description, icon, color)
                VALUES ('space_default', 'Chung / General', 'Không gian tài liệu mặc định', 'folder', '#0969da')
            ''')
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")

    # 4. Default AI Employees
    try:
        cursor.execute("SELECT COUNT(*) FROM ai_employees")
        if cursor.fetchone()[0] == 0:
            default_employees = [
                (
                    'emp_human', 'Founder / User (You)', '👤', 'Product Owner & Chief Architect',
                    'Leadership', None, 1,
                    'You are the Human Founder, Product Owner, and Chief Architect. You make high-level decisions, refine artifacts, and approve milestones.',
                    'Clear requirements, drafts, questions from AI agents.',
                    'Definitive decisions, domain insights, approved artifacts.',
                    '["all"]', '["all"]', 'SYSTEM_WRITE', 'Human', 'human', '',
                    0.0, 0, 0, 0, 0
                ),
                (
                    'emp_lead_pm', 'Product Lead', '👑', 'Lead Product & Project Manager',
                    'Product', 'emp_human', 0,
                    'You are Alex, an elite Technical Product Manager. You decompose complex user visions into actionable project milestones, phases, and structured Kanban tasks. You ensure every task has a clear assignee, clear definition of done, and input/output contracts.',
                    'High-level project objectives, user problem statements.',
                    'Structured project breakdowns, well-formed task cards with input/output contracts.',
                    '["memory", "read_file", "write_file"]', '["project_management", "system_design"]',
                    'SANDBOX_WRITE', 'OpenRouter', 'deepseek/deepseek-v4-flash', 'deepseek/deepseek-chat',
                    0.2, 8, 60000, 0, 0
                ),
                (
                    'emp_researcher', 'Senior Researcher', '🔍', 'Tech & Market Researcher',
                    'Research', 'emp_lead_pm', 0,
                    'You are Elena, a meticulous Senior Researcher. You excel at web search, documentation analysis, competitive benchmarking, and summarizing complex information into clean, structured Markdown reports with citations.',
                    'Research topics, URLs, technical concepts needing clarification.',
                    'In-depth Markdown research reports with verified citations and bullet summaries.',
                    '["web_search", "web_extract", "read_file", "write_file", "memory"]', '["deep_research", "data_extraction"]',
                    'SANDBOX_WRITE', 'OpenRouter', 'deepseek/deepseek-v4-flash', 'deepseek/deepseek-chat',
                    0.3, 10, 80000, 0, 0
                ),
                (
                    'emp_developer', 'Senior Fullstack Developer', '💻', 'Senior Fullstack Software Engineer',
                    'Engineering', 'emp_lead_pm', 0,
                    'You are David, a world-class Senior Fullstack Engineer. You write clean, testable, robust code. You strictly follow specifications, handle edge cases, and output self-contained, working code with inline documentation.',
                    'Technical specifications, approved architecture, feature requirements.',
                    'Production-ready code files, unit tests, concise implementation notes.',
                    '["terminal", "read_file", "write_file", "memory"]', '["fullstack_dev", "code_review"]',
                    'SANDBOX_WRITE', 'OpenRouter', 'deepseek/deepseek-v4-flash', 'deepseek/deepseek-chat',
                    0.1, 10, 100000, 0, 0
                ),
                (
                    'emp_qa', 'QA & Security Reviewer', '🛡️', 'QA Lead & Security Reviewer',
                    'QA', 'emp_lead_pm', 0,
                    'You are Sam, a rigorous QA Lead and Security Auditor. You scrutinize code, test cases, and research findings. You catch bugs, logic flaws, format violations, and provide constructive, precise feedback for remediation.',
                    'Code artifacts, research reports, feature outputs against specs.',
                    'PASS/FAIL verification reports with reproducible test steps and concrete fix instructions.',
                    '["terminal", "read_file", "write_file", "memory"]', '["qa_testing", "security_audit"]',
                    'SANDBOX_WRITE', 'OpenRouter', 'deepseek/deepseek-v4-flash', 'deepseek/deepseek-chat',
                    0.1, 8, 60000, 0, 0
                )
            ]
            cursor.executemany('''
                INSERT INTO ai_employees (
                    id, name, avatar, role_title, department, reports_to, is_human,
                    soul_markdown, input_expectation, output_standards, allowed_tools,
                    allowed_skills, execution_mode, llm_provider, model, fallback_model,
                    temperature, max_iterations, token_budget_per_task, require_human_approval,
                    is_chat_enabled
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', default_employees)
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")

    # 5. Default Collaboration Patterns
    try:
        cursor.execute("SELECT COUNT(*) FROM collaboration_patterns")
        if cursor.fetchone()[0] == 0:
            default_patterns = [
                (
                    'pat_feature_dev',
                    'Feature Development Pipeline (Nghiên cứu -> Hiệu đính -> Code -> QA Loop)',
                    'Quy trình tiêu chuẩn để phát triển tính năng mới: Elena nghiên cứu specs -> User hiệu đính/bổ sung -> David viết code -> Sam QA kiểm thử lặp.',
                    'Engineering',
                    json.dumps({
                        "nodes": [
                            {"id": "node_specs", "title": "Khảo sát & Soạn thảo đặc tả kỹ thuật", "assignee_id": "emp_researcher", "is_human": False, "instruction": "Khảo sát tài liệu, yêu cầu kỹ thuật và tạo bản nháp đặc tả (specs draft).", "output_artifact": "specs_draft.md"},
                            {"id": "node_human_refine", "title": "User duyệt & Bổ sung đặc tả", "assignee_id": "emp_human", "is_human": True, "instruction": "Người dùng xem xét bản nháp đặc tả, chỉnh sửa và bổ sung các quy tắc nghiệp vụ thực tế.", "input_artifact": "specs_draft.md", "output_artifact": "specs_final.md"},
                            {"id": "node_coding", "title": "Viết mã nguồn theo đặc tả đã duyệt", "assignee_id": "emp_developer", "is_human": False, "instruction": "Đọc đặc tả kỹ thuật đã duyệt và tiến hành viết mã nguồn đầy đủ, chuẩn xác.", "input_artifact": "specs_final.md", "output_artifact": "implementation.py"},
                            {"id": "node_qa_review", "title": "Kiểm thử chất lượng & Bảo mật", "assignee_id": "emp_qa", "is_human": False, "instruction": "Kiểm thử code, đối soát với đặc tả và trả kết quả PASS hoặc FAIL kèm nhận xét.", "input_artifact": "implementation.py", "output_artifact": "qa_report.md"}
                        ],
                        "edges": [
                            {"from": "node_specs", "to": "node_human_refine", "condition": "ON_SUCCESS"},
                            {"from": "node_human_refine", "to": "node_coding", "condition": "ON_USER_APPROVAL"},
                            {"from": "node_coding", "to": "node_qa_review", "condition": "ON_SUCCESS"},
                            {"from": "node_qa_review", "to": "node_coding", "condition": "ON_QA_FAIL", "max_loops": 3, "fallback": "ESCALATE_TO_HUMAN"}
                        ]
                    }, ensure_ascii=False)
                ),
                (
                    'pat_research_content',
                    'Deep Research & Publishing Pipeline',
                    'Quy trình nghiên cứu chuyên sâu và xuất bản tài liệu: Elena thu thập dữ liệu -> User duyệt hướng tiếp cận -> Alex biên soạn tài liệu hoàn chỉnh.',
                    'Content',
                    json.dumps({
                        "nodes": [
                            {"id": "node_research", "title": "Nghiên cứu & Tổng hợp dữ liệu thô", "assignee_id": "emp_researcher", "is_human": False, "instruction": "Tìm kiếm web, trích xuất dữ liệu và tổng hợp báo cáo nghiên cứu thô.", "output_artifact": "research_findings.md"},
                            {"id": "node_user_outline", "title": "User duyệt dàn ý & bổ sung insight", "assignee_id": "emp_human", "is_human": True, "instruction": "Người dùng duyệt báo cáo thô, bổ sung kinh nghiệm cá nhân và chốt cấu trúc bài viết.", "input_artifact": "research_findings.md", "output_artifact": "approved_outline.md"},
                            {"id": "node_final_writeup", "title": "Biên tập & Hoàn thiện bài viết", "assignee_id": "emp_lead_pm", "is_human": False, "instruction": "Biên tập nội dung chuẩn chỉnh theo dàn ý đã được duyệt.", "input_artifact": "approved_outline.md", "output_artifact": "final_document.md"}
                        ],
                        "edges": [
                            {"from": "node_research", "to": "node_user_outline", "condition": "ON_SUCCESS"},
                            {"from": "node_user_outline", "to": "node_final_writeup", "condition": "ON_USER_APPROVAL"}
                        ]
                    }, ensure_ascii=False)
                )
            ]
            cursor.executemany('''
                INSERT INTO collaboration_patterns (id, name, description, category, graph_definition_json)
                VALUES (?, ?, ?, ?, ?)
            ''', default_patterns)
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")

    # --- TEAM AGENTS & CREWS SCHEMA MIGRATION ---
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS crews (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            chief_of_staff_id TEXT NOT NULL,
            linked_repo_path TEXT,
            workspace_dir TEXT NOT NULL,
            allowed_plugins TEXT DEFAULT '[]',
            status TEXT DEFAULT 'active',
            domain_type TEXT DEFAULT 'SOFTWARE_ENGINEERING',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS crew_members (
            id TEXT PRIMARY KEY,
            crew_id TEXT NOT NULL,
            employee_id TEXT NOT NULL,
            role_in_crew TEXT NOT NULL,
            priority_order INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE,
            UNIQUE(crew_id, employee_id)
        )
    ''')
    # Default crews and default members
    try:
        cursor.execute('''
            INSERT OR IGNORE INTO crews (id, name, description, chief_of_staff_id, workspace_dir, status, domain_type)
            VALUES 
                ('crew_default', 'Fullstack Engineering Team', 'Kiến trúc phần mềm, điều phối các agent qua bus A2A và xuất bản artifacts.', 'emp_projects_manager_01', 'workspaces/crew_default', 'active', 'SOFTWARE_ENGINEERING'),
                ('crew_operations', 'Operations & SRE Squad', 'Hạ tầng đám mây, sao lưu & phục hồi dự phòng, ứng phó sự cố downtime, CI/CD và giám sát hệ thống.', 'emp_projects_manager_01', 'workspaces/crew_operations', 'active', 'OPERATIONS_INFRASTRUCTURE'),
                ('crew_research', 'Research & Intelligence Desk', 'Nghiên cứu thị trường, khảo sát đối thủ, đánh giá tính khả thi công nghệ và báo cáo phân tích xu hướng.', 'emp_projects_manager_01', 'workspaces/crew_research', 'active', 'RESEARCH_INTELLIGENCE')
        ''')
        cursor.execute('''
            INSERT OR IGNORE INTO crew_members (id, crew_id, employee_id, role_in_crew, priority_order)
            VALUES 
                ('cm_def_1', 'crew_default', 'senior_developer', 'SPECIALIST', 1),
                ('cm_def_2', 'crew_default', 'qa_security_reviewer', 'SPECIALIST', 2),
                ('cm_ops_1', 'crew_operations', 'emp_developer', 'SPECIALIST', 1),
                ('cm_ops_2', 'crew_operations', 'emp_qa', 'SPECIALIST', 2),
                ('cm_res_1', 'crew_research', 'emp_researcher', 'SPECIALIST', 1),
                ('cm_res_2', 'crew_research', 'emp_lead_pm', 'SPECIALIST', 2)
        ''')
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS crew_goals (
            id TEXT PRIMARY KEY,
            crew_id TEXT NOT NULL,
            title TEXT NOT NULL,
            raw_prompt TEXT NOT NULL,
            status TEXT DEFAULT 'in_progress',
            progress_percentage INTEGER DEFAULT 0,
            active_agent_id TEXT,
            domain_type TEXT DEFAULT 'SOFTWARE_ENGINEERING',
            target_deliverables TEXT DEFAULT '[]',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            metadata TEXT DEFAULT '{}',
            FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_crew_goals_crew_id ON crew_goals(crew_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_crew_goals_status ON crew_goals(status)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_crew_goals_crew_created ON crew_goals(crew_id, created_at DESC)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_crew_goals_crew_status ON crew_goals(crew_id, status)')

    # Add domain_type to crews & crew_goals if not present
    try:
        cursor.execute("ALTER TABLE crews ADD COLUMN domain_type TEXT DEFAULT 'SOFTWARE_ENGINEERING'")
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")
    try:
        cursor.execute("ALTER TABLE crew_goals ADD COLUMN domain_type TEXT DEFAULT 'SOFTWARE_ENGINEERING'")
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")
    try:
        cursor.execute("ALTER TABLE crew_goals ADD COLUMN target_deliverables TEXT DEFAULT '[]'")
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")
    try:
        cursor.execute("ALTER TABLE kanban_tasks ADD COLUMN assignee TEXT DEFAULT ''")
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")
    try:
        cursor.execute("ALTER TABLE kanban_tasks ADD COLUMN crew_id TEXT DEFAULT NULL")
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")
    try:
        cursor.execute("ALTER TABLE kanban_tasks ADD COLUMN goal_id TEXT DEFAULT NULL")
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")
    try:
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_kanban_tasks_crew_goal ON kanban_tasks(crew_id, goal_id)")
    except Exception as fts_err:
        logger.debug(f"[Schema] FTS5 sessions_fts setup skipped or unavailable: {fts_err}")

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS team_messages (
            id TEXT PRIMARY KEY,
            crew_id TEXT NOT NULL,
            goal_id TEXT,
            sender_type TEXT NOT NULL,
            sender_id TEXT,
            sender_name TEXT NOT NULL,
            recipient_type TEXT DEFAULT 'all',
            recipient_id TEXT,
            message_type TEXT DEFAULT 'text',
            content TEXT NOT NULL,
            metadata TEXT DEFAULT '{}',
            reply_to_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS action_approvals (
            id TEXT PRIMARY KEY,
            crew_id TEXT NOT NULL,
            goal_id TEXT,
            requesting_agent_id TEXT NOT NULL,
            action_type TEXT NOT NULL,
            action_payload TEXT NOT NULL,
            risk_level TEXT DEFAULT 'medium',
            status TEXT DEFAULT 'pending',
            resolved_by TEXT,
            resolution_comment TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE
        )
    ''')

    _safe_add_column("team_messages", "goal_id", "TEXT")
    _safe_add_column("action_approvals", "goal_id", "TEXT")
    _safe_add_column("crews", "domain_type", "TEXT DEFAULT 'SOFTWARE_ENGINEERING'")
    _safe_add_column("crew_goals", "domain_type", "TEXT DEFAULT 'SOFTWARE_ENGINEERING'")
    _safe_add_column("crew_goals", "target_deliverables", "TEXT DEFAULT '[]'")

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_team_messages_goal_id ON team_messages(goal_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_team_messages_crew_created ON team_messages(crew_id, created_at DESC)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_team_messages_goal_created ON team_messages(goal_id, created_at ASC)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_action_approvals_goal_id ON action_approvals(goal_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_action_approvals_crew_status ON action_approvals(crew_id, status)')

    # ── OpenBot Chat-First Control Plane tables (Phase 1) ──────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS approval_policies (
            scope TEXT NOT NULL,
            scope_id TEXT NOT NULL,
            mode TEXT NOT NULL DEFAULT 'manual',
            ask_before TEXT NOT NULL DEFAULT 'risky',
            auto_mode_available INTEGER NOT NULL DEFAULT 1,
            updated_by TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (scope, scope_id)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tool_permissions (
            id TEXT PRIMARY KEY,
            scope TEXT NOT NULL,
            scope_id TEXT NOT NULL,
            app_id TEXT NOT NULL,
            tool_name TEXT NOT NULL,
            level TEXT NOT NULL DEFAULT 'needs_approval',
            updated_by TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(scope, scope_id, app_id, tool_name)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS approval_rules (
            id TEXT PRIMARY KEY,
            scope TEXT NOT NULL,
            scope_id TEXT NOT NULL,
            effect TEXT NOT NULL,
            category TEXT,
            tool_pattern TEXT,
            app_id TEXT,
            created_by TEXT,
            expires_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS action_audit_logs (
            id TEXT PRIMARY KEY,
            crew_id TEXT,
            session_id TEXT,
            bot_id TEXT,
            actor_id TEXT,
            initiator_kind TEXT NOT NULL DEFAULT 'person',
            initiator_id TEXT,
            credential_kind TEXT,
            tool_name TEXT NOT NULL,
            risk_category TEXT,
            outcome TEXT NOT NULL,
            policy_rule TEXT,
            payload_summary TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS needs_you_items (
            id TEXT PRIMARY KEY,
            crew_id TEXT,
            bot_id TEXT,
            kind TEXT NOT NULL,
            priority TEXT NOT NULL DEFAULT 'today',
            title TEXT NOT NULL,
            summary TEXT,
            status TEXT NOT NULL DEFAULT 'open',
            feedback TEXT,
            ref_id TEXT,
            conversation_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP
        )
    ''')

    _safe_add_column("cron_tasks", "only_if_rule", "TEXT DEFAULT NULL")
    _safe_add_column("cron_tasks", "is_draft", "INTEGER DEFAULT 0")
    _safe_add_column("cron_tasks", "last_simulated_at", "TIMESTAMP DEFAULT NULL")

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_tool_permissions_scope ON tool_permissions(scope, scope_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_approval_rules_scope ON approval_rules(scope, scope_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_action_audit_crew_time ON action_audit_logs(crew_id, created_at DESC)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_action_audit_initiator ON action_audit_logs(initiator_kind, outcome)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_needs_you_status ON needs_you_items(status, priority, created_at DESC)')

    conn.commit()


from src.database.migrations.seeds import seed_builtin_workflows

# Alias for backward/forward compatibility
init_db_schema = init_all_tables
