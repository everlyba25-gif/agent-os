# Design Document: Agent-OS Codebase & Directory Restructuring

**Date:** 2026-11-19  
**Status:** Approved by User (Proceeding with Option 1: Safe In-Place Modernization)  
**Author:** Antigravity Senior Principal Engineer  

---

## 1. Executive Summary & Goals

Agent-OS has evolved rapidly through multiple architectural phases (Grok Bot, Team Workspace, Universal Workforce, Living Spaces, and Audio/Video Workflows). Over time, the project root accumulated **77 items** (41 loose files and 36 directories), including scattered scratch markdown files, redundant 0-byte database files, accidental root-level `node_modules`, logging into `src/`, stale PID files, and large test run artifacts tracked in Git.

### Goals
1. **Pristine Root Directory:** Clean the root down to standard repository files (`Dockerfile`, `docker-compose.yml`, `requirements.txt`, `pytest.ini`, `.env.example`, `.gitignore`, `README.md`, and the `agent-os` CLI launcher).
2. **Zero Functional Regression:** Ensure all runtime paths, API routes, database access, background workers, and web frontend continue to function without any breakage.
3. **Zero Data Loss:** Protect live `memory.db`, `uploads/`, `wiki/`, `workspaces/`, and archive all historical notes into `docs/archive/notes/`.
4. **Git Repository Hygiene:** Untrack large binaries, obsolete temp files, and caches (`temp/`, `scratch/`, `memory.db*`, `node_modules/`) from the Git index while keeping local files intact on disk.
5. **Standardized Runtime Logging:** Relocate `src/agent-os.log` to `var/log/agent-os.log` with backward-compatible read fallback in `src/api/main.py`.

---

## 2. Inventory & Migration Mapping

### A. Root Markdown & Notes -> `docs/archive/notes/` & `docs/plans/`
The following files at the root will be moved into `docs/`:
- `homnay.md` -> `docs/archive/notes/homnay.md`
- `improvement.md` -> `docs/archive/notes/improvement.md`
- `blockers.md` -> `docs/archive/notes/blockers.md`
- `blockers_report.md` -> `docs/archive/notes/blockers_report.md`
- `blockers_test.md` -> `docs/archive/notes/blockers_test.md`
- `blockers_updated.md` -> `docs/archive/notes/blockers_updated.md`
- `blog_post.md` -> `docs/archive/notes/blog_post.md`
- `ai_news_summary.txt` -> `docs/archive/notes/ai_news_summary.txt`
- `prompts_test.md` -> `docs/archive/notes/prompts_test.md`
- `poledocs.md` -> `docs/archive/notes/poledocs.md`
- `agent-os-detailt.md` -> `docs/archive/notes/agent-os-detail.md` (correcting typo)
- `proposal_agent_os.md` -> `docs/archive/notes/proposal_agent_os.md`
- `STABILITY_IMPLEMENTATION_PLAN.md` -> `docs/plans/STABILITY_IMPLEMENTATION_PLAN.md`
- `STATE.md` -> `docs/STATE.md` (or retained if referenced by tooling)
- `ai-agents-book/` -> `docs/archive/ai-agents-book/`

### B. Root Scripts & Tests -> Dedicated Directories
- `sweep_script.py` -> `scripts/sweep_stalled_tasks.py`
- `test_poledoc.py` -> `tests/test_poledoc_imports.py`

### C. Redundant & Stale Files (Safe Removal)
- `fs_1792594800.pid`: Stale dead PID file from October 2026.
- `agent-os.db` & `agent_os.db` (0-byte empty files at root): Remove.
- `src/memory.db` & `src/memory/memory.db` (0-byte empty files in src): Remove.
- `data/agent_memory.db`, `data/agent_os.db`, `data/memory.db` (0-byte empty files in data): Remove.
- `var/agent-os.db`, `var/poledoc.db` (0-byte empty files in var): Remove.
- `temp/agent-os.db` (0-byte empty file in temp): Remove.
- `.pytest-cache/` (typo directory at root with hyphen): Remove from Git and disk.

### D. Accidental Root Node.js Artifacts
- Root `package.json`, `package-lock.json`, and root `node_modules/`:
  - Verified: Only contained `imap` and `mailparser`.
  - The actual skill `skills/imap-smtp-email` already has its own isolated `package.json` and `node_modules/`.
  - The Next.js frontend is self-contained in `web/` with its own `package.json`.
  - Action: Untrack from Git, remove root `node_modules/`, `package.json`, and `package-lock.json`.

---

## 3. Data & Runtime Architecture

### A. SQLite Database (`memory.db`)
- **Active DB:** `memory.db` (47 MB) with `memory.db-wal` and `memory.db-shm`.
- **Strategy:**
  - Keep `data/` as the long-term target for persistent data.
  - To guarantee 100% backward compatibility with hardcoded references (`DB_PATH=./memory.db`, alembic.ini, test mocks), `memory.db` will remain accessible at `./memory.db` (or moved to `data/memory.db` with a symbolic link `./memory.db -> data/memory.db`).
  - Untrack `memory.db*` and stale backups (`memory.db.backup.20260830`) from Git so large database binaries are no longer checked into version control.

### B. Runtime Logging Relocation
- **Current Issue:** In `src/api/main.py`:
  ```python
  LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "agent-os.log")
  ```
  This resolves to `src/agent-os.log` (9.3 MB) inside the Python source tree.
- **Fix:** Update `LOG_FILE` to point to `var/log/agent-os.log`:
  ```python
  PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
  LOG_DIR = os.path.join(PROJECT_ROOT, "var", "log")
  os.makedirs(LOG_DIR, exist_ok=True)
  LOG_FILE = os.path.join(LOG_DIR, "agent-os.log")
  ```
  Additionally, update the log endpoint (`/api/logs`) to read from `var/log/agent-os.log` while falling back to `src/agent-os.log` or root `agent-os.log` if the new log file has not accumulated history yet.
- Move existing `src/agent-os.log` into `var/log/agent-os.log`.

### C. Persistent Storage Isolation
The following directories are preserved as-is with no path changes:
- `data/` (`openkb_workspaces`, `sandboxes`)
- `uploads/` (User files by space ID)
- `wiki/` (User/space wiki markdown files)
- `workspaces/` (Crew workspaces)
- `memory_layers/` (Agent personality, USER.md, MEMORY.md)
- `var/` (`run/` for PIDs, `log/` for logs)

---

## 4. Git Hygiene & `.gitignore` Standardization

Update `.gitignore` to strictly cover all runtime, ephemeral, and local data directories:
```gitignore
# Dependencies & Environments
venv/
node_modules/
.env
.env.*
!.env.example
.encryption_key
*.key

# Runtime & Ephemeral Directories
temp/
var/run/
var/log/
scratch/
.superpowers/

# Databases & SQLite Journal Files
*.db
*.db-shm
*.db-wal
*.backup*

# Logging
*.log
agent-os.log

# Python Cache & Testing
__pycache__/
*.py[cod]
*$py.class
.pytest_cache/
.pytest-cache/
.coverage
htmlcov/
.benchmarks/

# OS Specific
.DS_Store
Thumbs.db

# Models & Media
*.onnx
skills/tts/models/
```

Remove already-tracked files matching these rules from Git tracking via `git rm --cached` (retaining files on disk).

---

## 5. Verification & Testing Checklist

1. **Test Suite Verification:** Run `./venv/bin/pytest tests/test_workflow_compiler.py` and other core test suites to verify zero regression.
2. **Service Start / Status Verification:** Run `./agent-os status` and `./agent-os logs --tail 20` to verify CLI command resolution and log viewing.
3. **Database Connectivity:** Verify `src.memory.db` connects successfully to `memory.db` and can read active bots and kanban tasks.
4. **Git Cleanliness:** Verify `git status` shows a clean, organized root directory with zero untracked garbage.
