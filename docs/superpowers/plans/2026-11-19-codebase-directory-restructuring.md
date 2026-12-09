# Codebase Directory Restructuring Implementation Plan

- **Design Spec:** [2026-11-19-codebase-directory-restructuring-design.md](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/docs/superpowers/specs/2026-11-19-codebase-directory-restructuring-design.md)
- **Proposed Branch:** `main` (or feature branch if requested)
- **Target Date:** 2026-11-19

---

## Proposed Changes

### 1. Root Documentation & Notes Migration
- Create directory `docs/archive/notes/`.
- Move root `.md` and `.txt` files (`homnay.md`, `improvement.md`, `blockers*.md`, `blog_post.md`, `ai_news_summary.txt`, `prompts_test.md`, `poledocs.md`, `agent-os-detailt.md`, `proposal_agent_os.md`, `ai-agents-book/`) into `docs/archive/notes/`.
- Move `STABILITY_IMPLEMENTATION_PLAN.md` into `docs/plans/`.
- Move `STATE.md` into `docs/`.

### 2. Root Scripts & Tests Relocation
- Move `sweep_script.py` to `scripts/sweep_stalled_tasks.py`.
- Move `test_poledoc.py` to `tests/test_poledoc_imports.py`.

### 3. Redundant 0-byte DB & Stale Caches Removal
- Delete dead 0-byte SQLite files: `agent-os.db`, `agent_os.db`, `src/memory.db`, `src/memory/memory.db`, `data/agent_memory.db`, `data/agent_os.db`, `data/memory.db`, `var/agent-os.db`, `var/poledoc.db`, `temp/agent-os.db`.
- Remove dead PID file: `fs_1792594800.pid`.
- Remove typo cache directory `.pytest-cache`.

### 4. Root Node.js Cleanup
- Remove accidental root `package.json`, `package-lock.json`, and `node_modules/` (the skill `skills/imap-smtp-email` and the frontend `web/` have their own package management).

### 5. Runtime Logging Relocation
- Modify `src/api/main.py`:
  - Relocate `LOG_FILE` to `var/log/agent-os.log`.
  - Add fallback in `/api/logs` endpoint to read from `var/log/agent-os.log` with graceful fallback to legacy log locations.
- Relocate current `src/agent-os.log` (9.3 MB) to `var/log/agent-os.log`.

### 6. `.gitignore` & Git Index Hygiene
- Update `.gitignore` to ignore:
  - `temp/`, `scratch/`, `var/log/`, `var/run/`
  - `*.db`, `*.db-shm`, `*.db-wal`, `*.backup*`
  - `.pytest-cache/`, `.pytest_cache/`
- Untrack committed caches, temp data, and DB binaries (`git rm --cached`) without deleting user files on disk.

---

## Tasks

### Task 1: Create `docs/archive/notes/` and Relocate Root Notes & Docs
**Files to touch:**
- Root markdown/text files (`homnay.md`, `improvement.md`, `blockers*.md`, `blog_post.md`, `ai_news_summary.txt`, `prompts_test.md`, `poledocs.md`, `agent-os-detailt.md`, `proposal_agent_os.md`, `STABILITY_IMPLEMENTATION_PLAN.md`, `STATE.md`)
- `ai-agents-book/`

**Steps:**
1. Create `docs/archive/notes/` directory.
2. Move historical notes:
   ```bash
   mv homnay.md docs/archive/notes/
   mv improvement.md docs/archive/notes/
   mv blockers.md blockers_report.md blockers_test.md blockers_updated.md docs/archive/notes/
   mv blog_post.md ai_news_summary.txt prompts_test.md poledocs.md docs/archive/notes/
   mv agent-os-detailt.md docs/archive/notes/agent-os-detail.md
   mv proposal_agent_os.md docs/archive/notes/
   mv ai-agents-book docs/archive/ai-agents-book
   ```
3. Move plans/state:
   ```bash
   mv STABILITY_IMPLEMENTATION_PLAN.md docs/plans/
   mv STATE.md docs/STATE.md
   ```
4. Verify files exist in destination and are gone from root.
5. Commit changes: `docs: relocate root notes and planning docs into docs/archive/notes`

---

### Task 2: Relocate Scripts and Tests from Root
**Files to touch:**
- `sweep_script.py` -> `scripts/sweep_stalled_tasks.py`
- `test_poledoc.py` -> `tests/test_poledoc_imports.py`

**Steps:**
1. Move `sweep_script.py` to `scripts/sweep_stalled_tasks.py`.
2. Move `test_poledoc.py` to `tests/test_poledoc_imports.py`.
3. Verify test runs cleanly:
   ```bash
   ./venv/bin/python tests/test_poledoc_imports.py
   ```
4. Commit changes: `refactor: move root sweep script and poledoc test into scripts and tests`

---

### Task 3: Remove Redundant 0-byte DBs, Stale PIDs, and Cache Artifacts
**Files to touch:**
- `agent-os.db`, `agent_os.db`
- `src/memory.db`, `src/memory/memory.db`
- `data/agent_memory.db`, `data/agent_os.db`, `data/memory.db`
- `var/agent-os.db`, `var/poledoc.db`
- `temp/agent-os.db`
- `fs_1792594800.pid`
- `.pytest-cache/`

**Steps:**
1. Verify each candidate 0-byte file has size 0 before removing:
   ```bash
   for f in agent-os.db agent_os.db src/memory.db src/memory/memory.db data/agent_memory.db data/agent_os.db data/memory.db var/agent-os.db var/poledoc.db temp/agent-os.db; do
     if [ -f "$f" ] && [ ! -s "$f" ]; then rm -f "$f"; fi
   done
   ```
2. Remove stale PID: `rm -f fs_1792594800.pid`.
3. Remove typo pytest cache: `rm -rf .pytest-cache`.
4. Commit changes: `chore: purge 0-byte dummy databases and stale root pid`

---

### Task 4: Remove Root Node.js Dependencies
**Files to touch:**
- `package.json`
- `package-lock.json`
- `node_modules/`

**Steps:**
1. Verify `skills/imap-smtp-email` retains its own dependencies:
   ```bash
   ls -la skills/imap-smtp-email/package.json
   ```
2. Untrack and remove root node artifacts:
   ```bash
   git rm -r -f --cached node_modules package.json package-lock.json 2>/dev/null || true
   rm -rf node_modules package.json package-lock.json
   ```
3. Commit changes: `chore: remove accidental root node_modules and package.json`

---

### Task 5: Relocate Runtime Logging to `var/log/agent-os.log`
**Files to touch:**
- `src/api/main.py`
- `src/agent-os.log`

**Steps:**
1. In `src/api/main.py`:
   - Change `LOG_FILE` to point to `var/log/agent-os.log`:
     ```python
     PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
     LOG_DIR = os.path.join(PROJECT_ROOT, "var", "log")
     os.makedirs(LOG_DIR, exist_ok=True)
     LOG_FILE = os.path.join(LOG_DIR, "agent-os.log")
     ```
   - In endpoint `/api/logs`: check `var/log/agent-os.log`, and if it doesn't exist or is empty, fallback to legacy locations (`src/agent-os.log` or root `agent-os.log`).
2. Move existing `src/agent-os.log` to `var/log/agent-os.log`.
3. Verify logging works by inspecting log output via `./agent-os logs --tail 10`.
4. Commit changes: `fix(logging): relocate agent-os.log from src to var/log with backwards compatibility`

---

### Task 6: Standardize `.gitignore` and Untrack Large Binary / Scratch Caches
**Files to touch:**
- `.gitignore`
- Git index for `temp/`, `scratch/`, `memory.db*`, `memory.db.backup*`, `.env.backup*`

**Steps:**
1. Update `.gitignore` with comprehensive rules:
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

   # Piper TTS Models
   *.onnx
   skills/tts/models/
   ```
2. Remove large binary/scratch files from Git index while keeping local files intact:
   ```bash
   git rm -r --cached temp scratch memory.db memory.db-shm memory.db-wal memory.db.backup.20260830 .env.backup.20260830 2>/dev/null || true
   ```
3. Commit changes: `chore(git): standardize gitignore and untrack binary databases and scratch caches`

---

### Task 7: Comprehensive Verification & Regression Check
**Steps:**
1. Run automated pytest suite:
   ```bash
   ./venv/bin/pytest tests/test_workflow_compiler.py -v
   ./venv/bin/pytest tests/test_production_hardening.py -v
   ```
2. Verify CLI status and service management:
   ```bash
   ./agent-os status
   ./agent-os logs --tail 20
   ```
3. Verify live database connection:
   ```bash
   ./venv/bin/python -c "from src.memory.db import memory_db; print('Connected! Bots count:', len(memory_db.list_bots()))"
   ```
4. Verify root directory cleanliness:
   ```bash
   ls -la
   ```
   Confirm root contains only canonical repo entries.
