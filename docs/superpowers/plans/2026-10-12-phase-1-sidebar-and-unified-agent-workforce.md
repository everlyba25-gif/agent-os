# Phase 1: Clean Sidebar Navigation & Unified Agent Workforce Studio Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Thu gọn thanh điều hướng Sidebar của Agent-OS về 4 trung tâm cốt lõi và hợp nhất hai màn hình quản lý Agent (Profiles và AI Company Employees) thành một Workforce Studio duy nhất với thực thể chuẩn hóa `AgentEntity`.

**Architecture:** Xây dựng tầng API Adapter thống nhất `src/api/workforce_router.py` đồng bộ hai chiều giữa `agent_profiles` và `employees` trong SQLite. Trên Frontend, xây dựng module `web/src/components/workforce/WorkforceStudio.tsx` hỗ trợ cả Grid View và Org Chart View, đồng thời tinh gọn `web/src/app/page.tsx` loại bỏ 22 tab phân mảnh.

**Tech Stack:** FastAPI (Python), SQLite / memory_db, Next.js 16, React 19, TypeScript, Lucide Icons, Vitest, Pytest.

## Global Constraints
- Bảo toàn dữ liệu 100%: Mọi agent profile và employee hiện có trong SQLite phải được giữ nguyên và truy xuất được qua API mới.
- Không làm gián đoạn luồng Chat (`Chat.tsx`) và luồng Kanban (`KanbanBoard.tsx`).
- Mọi thao tác chọn "Active in Chat" trên Agent mới phải đồng bộ tức thì vào SQLite và prompt cache của hệ thống.
- Các công cụ kỹ thuật (`models`, `env`, `mcp`, `channels`, `system`, `pty`) được truy cập thông qua `UnifiedSettingsModal` tại chân sidebar, không xuất hiện trên thanh workspace chính.

---

### Task 1: Backend Unified Workforce API Adapter

**Files:**
- Create: `src/api/workforce_router.py`
- Modify: `src/api/main.py`
- Test: `tests/test_workforce_api.py`

**Interfaces:**
- Produces:
  - `GET /api/v1/workforce/agents` -> Returns `{"agents": AgentEntity[]}`
  - `POST /api/v1/workforce/agents` -> Creates agent in both DB tables, returns `{"agent": AgentEntity, "ok": True}`
  - `PUT /api/v1/workforce/agents/{agent_id}` -> Updates agent, returns `{"agent": AgentEntity, "ok": True}`
  - `DELETE /api/v1/workforce/agents/{agent_id}` -> Deletes agent, returns `{"ok": True}`
  - `POST /api/v1/workforce/agents/{agent_id}/activate` -> Sets active profile, returns `{"active_profile": str, "ok": True}`

- [ ] **Step 1: Write the failing test**

Create `tests/test_workforce_api.py`:
```python
import pytest
from fastapi.testclient import TestClient
from src.memory.db import memory_db

def test_workforce_api_crud_and_activation():
    # Lazy import to test actual app router registration
    from src.api.main import app
    client = TestClient(app)

    # 1. Test List Agents
    res = client.get("/api/v1/workforce/agents")
    assert res.status_code == 200
    data = res.json()
    assert "agents" in data
    assert isinstance(data["agents"], list)

    # 2. Test Create Unified Agent
    new_agent_payload = {
        "name": "Test-Architect-Agent",
        "role_title": "Principal Architect",
        "department": "Engineering",
        "llm_provider": "Default",
        "model": "claude-3-7-sonnet",
        "soul_markdown": "You are a software architect.",
        "allowed_tools": ["web_search", "read_file", "write_file"],
        "color": "#6366f1"
    }
    create_res = client.post("/api/v1/workforce/agents", json=new_agent_payload)
    assert create_res.status_code == 200
    created_agent = create_res.json()["agent"]
    assert created_agent["name"] == "Test-Architect-Agent"
    agent_id = created_agent["id"]

    # 3. Test Activate Agent for Chat
    act_res = client.post(f"/api/v1/workforce/agents/{agent_id}/activate")
    assert act_res.status_code == 200
    assert act_res.json()["ok"] is True

    # Verify active profile in memory_db
    active = memory_db.get_active_profile()
    assert active is not None
    assert active["name"] == "Test-Architect-Agent"

    # 4. Cleanup
    del_res = client.delete(f"/api/v1/workforce/agents/{agent_id}")
    assert del_res.status_code == 200
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_workforce_api.py -v`
Expected: FAIL with 404 Not Found on `/api/v1/workforce/agents`

- [ ] **Step 3: Implement `src/api/workforce_router.py` and register in `src/api/main.py`**

Create `src/api/workforce_router.py`:
```python
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from src.memory.db import memory_db
from src.api.chat import clear_prompt_cache
import uuid
import re

workforce_router = APIRouter(prefix="/workforce", tags=["Workforce"])


class AgentEntitySchema(BaseModel):
    id: str
    name: str
    avatar: str = "🤖"
    color: str = "#388bfd"
    role_title: str = "Specialist"
    department: str = "Engineering"
    reports_to: Optional[str] = None
    is_human: bool = False
    llm_provider: str = "Default"
    model: str = "default"
    fallback_model: Optional[str] = None
    temperature: float = 0.7
    soul_markdown: str = ""
    max_iterations: int = 15
    llm_timeout: int = 15
    allowed_tools: List[str] = Field(default_factory=list)
    allowed_skills: List[str] = Field(default_factory=list)
    require_human_approval: bool = False
    is_active: bool = False


class AgentCreatePayload(BaseModel):
    name: str
    avatar: Optional[str] = "🤖"
    color: Optional[str] = "#388bfd"
    role_title: Optional[str] = "Specialist"
    department: Optional[str] = "Engineering"
    reports_to: Optional[str] = None
    llm_provider: Optional[str] = "Default"
    model: Optional[str] = "default"
    temperature: Optional[float] = 0.7
    soul_markdown: Optional[str] = ""
    max_iterations: Optional[int] = 15
    allowed_tools: Optional[List[str]] = Field(default_factory=list)
    allowed_skills: Optional[List[str]] = Field(default_factory=list)


def _convert_row_to_agent_entity(profile: Dict[str, Any], employee: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    emp = employee or {}
    agent_id = str(emp.get("id") or profile.get("name") or uuid.uuid4())
    name = profile.get("name") or emp.get("name") or "Agent"
    
    tools = emp.get("allowed_tools")
    if isinstance(tools, str):
        try:
            import json
            tools = json.loads(tools)
        except Exception:
            tools = []
    elif not isinstance(tools, list):
        tools = ["web_search", "read_file", "write_file", "memory"]

    skills = emp.get("allowed_skills")
    if isinstance(skills, str):
        try:
            import json
            skills = json.loads(skills)
        except Exception:
            skills = []
    elif not isinstance(skills, list):
        skills = []

    return {
        "id": agent_id,
        "name": name,
        "avatar": emp.get("avatar") or "🤖",
        "color": profile.get("color") or "#388bfd",
        "role_title": emp.get("role_title") or "Specialist",
        "department": emp.get("department") or "Engineering",
        "reports_to": emp.get("reports_to"),
        "is_human": bool(emp.get("is_human", False)),
        "llm_provider": profile.get("provider") or emp.get("llm_provider") or "Default",
        "model": profile.get("model") or emp.get("model") or "default",
        "fallback_model": emp.get("fallback_model"),
        "temperature": float(emp.get("temperature", 0.7)),
        "soul_markdown": profile.get("soul_content") or emp.get("soul_markdown") or "",
        "max_iterations": int(profile.get("max_iterations") or emp.get("max_iterations") or 15),
        "llm_timeout": int(profile.get("llm_timeout") or 15),
        "allowed_tools": tools,
        "allowed_skills": skills,
        "require_human_approval": bool(emp.get("require_human_approval", False)),
        "is_active": bool(profile.get("is_active", 0) == 1),
    }


@workforce_router.get("/agents")
async def list_workforce_agents():
    profiles = memory_db.get_profiles(include_tests=True)
    employees = []
    try:
        from src.agents.employee_manager import employee_manager
        employees = employee_manager.list_employees()
    except Exception:
        employees = []

    emp_map = {e.get("name"): e for e in employees if isinstance(e, dict) and e.get("name")}
    
    agents = []
    seen_names = set()
    for p in profiles:
        p_name = p.get("name")
        seen_names.add(p_name)
        emp_match = emp_map.get(p_name)
        agents.append(_convert_row_to_agent_entity(p, emp_match))

    for e in employees:
        e_name = e.get("name")
        if e_name and e_name not in seen_names:
            fake_profile = {
                "name": e_name,
                "provider": e.get("llm_provider", "Default"),
                "model": e.get("model", "default"),
                "soul_content": e.get("soul_markdown", ""),
                "color": "#388bfd",
                "is_active": 0
            }
            agents.append(_convert_row_to_agent_entity(fake_profile, e))
            seen_names.add(e_name)

    return {"agents": agents}


@workforce_router.post("/agents")
async def create_workforce_agent(payload: AgentCreatePayload):
    slug_name = payload.name.strip()
    if not re.match(r"^[a-zA-Z0-9_\-\s]+$", slug_name):
        raise HTTPException(status_code=400, detail="Tên Agent không hợp lệ.")

    # 1. Create in agent_profiles
    existing_profiles = memory_db.get_profiles(include_tests=True)
    if any(p["name"].lower() == slug_name.lower() for p in existing_profiles):
        raise HTTPException(status_code=400, detail=f"Agent '{slug_name}' đã tồn tại.")

    memory_db.create_profile(
        name=slug_name,
        provider=payload.llm_provider or "Default",
        model=payload.model or "default",
        soul_content=payload.soul_markdown or "",
        color=payload.color or "#388bfd",
        max_iterations=payload.max_iterations or 15,
    )

    # 2. Create in employees
    emp_id = f"emp-{uuid.uuid4().hex[:8]}"
    try:
        from src.agents.employee_manager import employee_manager
        import json
        employee_manager.create_employee({
            "id": emp_id,
            "name": slug_name,
            "avatar": payload.avatar or "🤖",
            "role_title": payload.role_title or "Specialist",
            "department": payload.department or "Engineering",
            "reports_to": payload.reports_to,
            "soul_markdown": payload.soul_markdown or "",
            "allowed_tools": json.dumps(payload.allowed_tools or []),
            "allowed_skills": json.dumps(payload.allowed_skills or []),
            "llm_provider": payload.llm_provider or "Default",
            "model": payload.model or "default",
            "temperature": payload.temperature or 0.7,
            "max_iterations": payload.max_iterations or 15,
        })
    except Exception as e:
        pass

    agent_entity = {
        "id": slug_name,
        "name": slug_name,
        "avatar": payload.avatar or "🤖",
        "color": payload.color or "#388bfd",
        "role_title": payload.role_title or "Specialist",
        "department": payload.department or "Engineering",
        "reports_to": payload.reports_to,
        "is_human": False,
        "llm_provider": payload.llm_provider or "Default",
        "model": payload.model or "default",
        "temperature": payload.temperature or 0.7,
        "soul_markdown": payload.soul_markdown or "",
        "max_iterations": payload.max_iterations or 15,
        "llm_timeout": 15,
        "allowed_tools": payload.allowed_tools or [],
        "allowed_skills": payload.allowed_skills or [],
        "require_human_approval": False,
        "is_active": False,
    }
    return {"agent": agent_entity, "ok": True}


@workforce_router.post("/agents/{agent_id}/activate")
async def activate_workforce_agent(agent_id: str):
    profiles = memory_db.get_profiles(include_tests=True)
    target = None
    for p in profiles:
        if p["name"] == agent_id or str(p.get("id")) == agent_id:
            target = p["name"]
            break

    if not target:
        target = agent_id

    memory_db.set_active_profile(target)
    clear_prompt_cache()
    return {"active_profile": target, "ok": True}


@workforce_router.delete("/agents/{agent_id}")
async def delete_workforce_agent(agent_id: str):
    if agent_id == "default":
        raise HTTPException(status_code=400, detail="Không thể xóa Agent mặc định.")
    try:
        memory_db.delete_profile(agent_id)
    except Exception:
        pass

    try:
        from src.agents.employee_manager import employee_manager
        employee_manager.delete_employee(agent_id)
    except Exception:
        pass

    clear_prompt_cache()
    return {"ok": True}
```

In `src/api/main.py`:
- Import `from src.api.workforce_router import workforce_router`
- Register:
  ```python
  app.include_router(workforce_router, prefix="/api")
  api_v1_router.include_router(workforce_router)
  ```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_workforce_api.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/api/workforce_router.py src/api/main.py tests/test_workforce_api.py
git commit -m "feat(workforce): add unified workforce api adapter"
```

---

### Task 2: Frontend Data Types & Workforce API Client

**Files:**
- Create: `web/src/lib/workforce-types.ts`
- Create: `web/src/utils/workforce-api.ts`
- Test: `web/tests/workforce_api.test.ts`

**Interfaces:**
- Produces:
  - `export interface AgentEntity`
  - `export interface CreateAgentPayload`
  - `fetchWorkforceAgents(): Promise<AgentEntity[]>`
  - `activateWorkforceAgent(agentId: string): Promise<boolean>`
  - `createWorkforceAgent(payload: CreateAgentPayload): Promise<AgentEntity>`
  - `deleteWorkforceAgent(agentId: string): Promise<boolean>`

- [ ] **Step 1: Write the failing test**

Create `web/tests/workforce_api.test.ts`:
```typescript
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { 
  fetchWorkforceAgents, 
  activateWorkforceAgent, 
  createWorkforceAgent,
  deleteWorkforceAgent 
} from '../src/utils/workforce-api';

describe('Workforce API Client', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('fetchWorkforceAgents calls correct endpoint and returns agents', async () => {
    const mockAgents = [
      { id: 'agent-1', name: 'Researcher', role_title: 'Lead Researcher', department: 'Research', is_active: true }
    ];
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ agents: mockAgents })
    });

    const agents = await fetchWorkforceAgents();
    expect(global.fetch).toHaveBeenCalledWith(expect.stringContaining('/workforce/agents'));
    expect(agents).toHaveLength(1);
    expect(agents[0].name).toBe('Researcher');
  });

  it('activateWorkforceAgent sends POST to activate endpoint', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ ok: true })
    });

    const success = await activateWorkforceAgent('agent-1');
    expect(global.fetch).toHaveBeenCalledWith(
      expect.stringContaining('/workforce/agents/agent-1/activate'),
      expect.objectContaining({ method: 'POST' })
    );
    expect(success).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm --prefix web run test web/tests/workforce_api.test.ts`
Expected: FAIL with "Cannot find module '../src/utils/workforce-api'"

- [ ] **Step 3: Implement `web/src/lib/workforce-types.ts` and `web/src/utils/workforce-api.ts`**

Create `web/src/lib/workforce-types.ts`:
```typescript
export interface AgentEntity {
  id: string;
  name: string;
  avatar: string;
  color: string;
  role_title: string;
  department: string;
  reports_to: string | null;
  is_human: boolean;
  llm_provider: string;
  model: string;
  fallback_model?: string;
  temperature: number;
  soul_markdown: string;
  max_iterations: number;
  llm_timeout: number;
  allowed_tools: string[];
  allowed_skills: string[];
  require_human_approval: boolean;
  is_active: boolean;
}

export interface CreateAgentPayload {
  name: string;
  avatar?: string;
  color?: string;
  role_title?: string;
  department?: string;
  reports_to?: string | null;
  llm_provider?: string;
  model?: string;
  temperature?: number;
  soul_markdown?: string;
  max_iterations?: number;
  allowed_tools?: string[];
  allowed_skills?: string[];
}
```

Create `web/src/utils/workforce-api.ts`:
```typescript
import { getApiUrl } from './api';
import { AgentEntity, CreateAgentPayload } from '../lib/workforce-types';

export async function fetchWorkforceAgents(): Promise<AgentEntity[]> {
  const res = await fetch(getApiUrl('/workforce/agents'));
  if (!res.ok) {
    throw new Error('Failed to fetch workforce agents');
  }
  const data = await res.json();
  return data.agents || [];
}

export async function activateWorkforceAgent(agentId: string): Promise<boolean> {
  const res = await fetch(getApiUrl(`/workforce/agents/${encodeURIComponent(agentId)}/activate`), {
    method: 'POST'
  });
  return res.ok;
}

export async function createWorkforceAgent(payload: CreateAgentPayload): Promise<AgentEntity> {
  const res = await fetch(getApiUrl('/workforce/agents'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to create agent');
  }
  const data = await res.json();
  return data.agent;
}

export async function deleteWorkforceAgent(agentId: string): Promise<boolean> {
  const res = await fetch(getApiUrl(`/workforce/agents/${encodeURIComponent(agentId)}`), {
    method: 'DELETE'
  });
  return res.ok;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `npm --prefix web run test web/tests/workforce_api.test.ts`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add web/src/lib/workforce-types.ts web/src/utils/workforce-api.ts web/tests/workforce_api.test.ts
git commit -m "feat(web): add workforce types and api client"
```

---

### Task 3: Unified Workforce Studio UI Component

**Files:**
- Create: `web/src/components/workforce/AgentCard.tsx`
- Create: `web/src/components/workforce/AgentDrawer.tsx`
- Create: `web/src/components/workforce/WorkforceStudio.tsx`
- Test: `web/tests/workforce_studio.test.ts`

**Interfaces:**
- Produces:
  - `<WorkforceStudio onActivateProfile={...} onNavigateToChat={...} />`
  - Top Bar: Search, Department filter, View switch (`Grid` / `Org Chart`), Add Agent button.
  - Agent Card: Displays avatar, name, department badge, model, and active chat switch.
  - Agent Drawer: Form for adding/editing agents.

- [ ] **Step 1: Write the failing test**

Create `web/tests/workforce_studio.test.ts`:
```typescript
import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('WorkforceStudio Component Files', () => {
  it('WorkforceStudio exports default component', () => {
    const studioPath = path.resolve(__dirname, '../src/components/workforce/WorkforceStudio.tsx');
    expect(fs.existsSync(studioPath)).toBe(true);
    const content = fs.readFileSync(studioPath, 'utf8');
    expect(content).toContain('export default function WorkforceStudio');
    expect(content).toContain('activeView');
    expect(content).toContain('activateWorkforceAgent');
  });

  it('AgentCard contains activation button and role badge', () => {
    const cardPath = path.resolve(__dirname, '../src/components/workforce/AgentCard.tsx');
    expect(fs.existsSync(cardPath)).toBe(true);
    const content = fs.readFileSync(cardPath, 'utf8');
    expect(content).toContain('Kích hoạt Chat');
    expect(content).toContain('role_title');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm --prefix web run test web/tests/workforce_studio.test.ts`
Expected: FAIL with "file does not exist"

- [ ] **Step 3: Implement `AgentCard.tsx`, `AgentDrawer.tsx`, and `WorkforceStudio.tsx`**

Create `web/src/components/workforce/AgentCard.tsx`:
```tsx
'use client';

import React from 'react';
import { AgentEntity } from '@/lib/workforce-types';
import { MessageSquare, Sparkles, CheckCircle2, Pencil, Trash2 } from 'lucide-react';

interface AgentCardProps {
  agent: AgentEntity;
  onActivate: (agent: AgentEntity) => void;
  onEdit: (agent: AgentEntity) => void;
  onDelete: (agent: AgentEntity) => void;
}

const DEPT_COLORS: Record<string, { bg: string; text: string }> = {
  Engineering: { bg: 'rgba(59, 130, 246, 0.1)', text: '#2563eb' },
  Leadership: { bg: 'rgba(99, 102, 241, 0.1)', text: '#6366f1' },
  Content: { bg: 'rgba(16, 185, 129, 0.1)', text: '#059669' },
  Research: { bg: 'rgba(139, 92, 246, 0.1)', text: '#7c3aed' },
  Operations: { bg: 'rgba(14, 165, 233, 0.1)', text: '#0284c7' }
};

export default function AgentCard({ agent, onActivate, onEdit, onDelete }: AgentCardProps) {
  const deptStyle = DEPT_COLORS[agent.department] || { bg: 'rgba(107, 114, 128, 0.1)', text: '#4b5563' };

  return (
    <div style={{
      background: 'var(--panel-bg, #ffffff)',
      border: agent.is_active ? '2px solid var(--accent-color, #2563eb)' : '1px solid var(--border-color, #e5e7eb)',
      borderRadius: '12px',
      padding: '16px',
      display: 'flex',
      flexDirection: 'column',
      gap: '12px',
      boxShadow: agent.is_active ? '0 4px 16px rgba(37, 99, 235, 0.12)' : '0 2px 4px rgba(0,0,0,0.02)',
      position: 'relative'
    }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            width: '40px',
            height: '40px',
            borderRadius: '10px',
            background: agent.color || '#388bfd',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: '1.2rem',
            color: '#fff'
          }}>
            {agent.avatar || '🤖'}
          </div>
          <div>
            <div style={{ fontWeight: 700, fontSize: '0.98rem', color: 'var(--text-primary)' }}>
              {agent.name}
            </div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
              {agent.role_title}
            </div>
          </div>
        </div>

        <span style={{
          fontSize: '0.72rem',
          fontWeight: 600,
          padding: '2px 8px',
          borderRadius: '999px',
          background: deptStyle.bg,
          color: deptStyle.text
        }}>
          {agent.department}
        </span>
      </div>

      <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', display: 'flex', gap: '8px', alignItems: 'center' }}>
        <Sparkles size={14} style={{ color: 'var(--accent-color)' }} />
        <span>Model: <strong>{agent.model || 'default'}</strong></span>
      </div>

      <div style={{
        marginTop: 'auto',
        paddingTop: '10px',
        borderTop: '1px solid var(--border-light, #f3f4f6)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between'
      }}>
        <button
          onClick={() => onActivate(agent)}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '6px 12px',
            borderRadius: '6px',
            border: 'none',
            cursor: 'pointer',
            fontSize: '0.82rem',
            fontWeight: 600,
            background: agent.is_active ? 'var(--accent-color, #2563eb)' : 'rgba(37, 99, 235, 0.08)',
            color: agent.is_active ? '#fff' : 'var(--accent-color, #2563eb)',
            transition: 'all 0.15s ease'
          }}
        >
          {agent.is_active ? <CheckCircle2 size={14} /> : <MessageSquare size={14} />}
          <span>{agent.is_active ? 'Đang chat' : 'Kích hoạt Chat'}</span>
        </button>

        <div style={{ display: 'flex', gap: '4px' }}>
          <button
            onClick={() => onEdit(agent)}
            title="Chỉnh sửa"
            style={{ background: 'transparent', border: 'none', padding: '6px', cursor: 'pointer', color: 'var(--text-secondary)' }}
          >
            <Pencil size={15} />
          </button>
          <button
            onClick={() => onDelete(agent)}
            title="Xóa"
            style={{ background: 'transparent', border: 'none', padding: '6px', cursor: 'pointer', color: '#ef4444' }}
          >
            <Trash2 size={15} />
          </button>
        </div>
      </div>
    </div>
  );
}
```

Create `web/src/components/workforce/AgentDrawer.tsx`:
```tsx
'use client';

import React, { useState } from 'react';
import { CreateAgentPayload } from '@/lib/workforce-types';
import { X, Save } from 'lucide-react';

interface AgentDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  onSave: (payload: CreateAgentPayload) => Promise<void>;
  initialData?: any;
}

export default function AgentDrawer({ isOpen, onClose, onSave, initialData }: AgentDrawerProps) {
  const [name, setName] = useState(initialData?.name || '');
  const [roleTitle, setRoleTitle] = useState(initialData?.role_title || 'Specialist');
  const [department, setDepartment] = useState(initialData?.department || 'Engineering');
  const [model, setModel] = useState(initialData?.model || 'claude-3-7-sonnet');
  const [soulMarkdown, setSoulMarkdown] = useState(initialData?.soul_markdown || '');
  const [color, setColor] = useState(initialData?.color || '#388bfd');
  const [loading, setLoading] = useState(false);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await onSave({
        name,
        role_title: roleTitle,
        department,
        model,
        soul_markdown: soulMarkdown,
        color
      });
      onClose();
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      background: 'rgba(0,0,0,0.4)',
      zIndex: 1000,
      display: 'flex',
      justifyContent: 'flex-end'
    }}>
      <div style={{
        width: '460px',
        maxWidth: '100%',
        background: 'var(--panel-bg, #ffffff)',
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        boxShadow: '-4px 0 24px rgba(0,0,0,0.15)'
      }}>
        <div style={{
          padding: '16px 20px',
          borderBottom: '1px solid var(--border-color)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between'
        }}>
          <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 700 }}>
            {initialData ? 'Chỉnh sửa Tác nhân' : 'Thêm Tác nhân Mới'}
          </h3>
          <button onClick={onClose} style={{ background: 'transparent', border: 'none', cursor: 'pointer' }}>
            <X size={18} />
          </button>
        </div>

        <form onSubmit={handleSubmit} style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '14px', flex: 1, overflowY: 'auto' }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '4px' }}>Tên Tác nhân</label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="VD: Senior-Copywriter"
              style={{ width: '100%', padding: '8px 10px', borderRadius: '6px', border: '1px solid var(--border-color)' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '4px' }}>Chức danh / Vai trò</label>
            <input
              type="text"
              value={roleTitle}
              onChange={(e) => setRoleTitle(e.target.value)}
              placeholder="VD: Chuyên viên Nội dung"
              style={{ width: '100%', padding: '8px 10px', borderRadius: '6px', border: '1px solid var(--border-color)' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '4px' }}>Phòng ban</label>
            <select
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              style={{ width: '100%', padding: '8px 10px', borderRadius: '6px', border: '1px solid var(--border-color)' }}
            >
              <option value="Engineering">Kỹ thuật (Engineering)</option>
              <option value="Content">Nội dung (Content)</option>
              <option value="Research">Nghiên cứu (Research)</option>
              <option value="Leadership">Điều hành (Leadership)</option>
              <option value="Operations">Vận hành (Operations)</option>
            </select>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '4px' }}>Model LLM</label>
            <input
              type="text"
              value={model}
              onChange={(e) => setModel(e.target.value)}
              placeholder="claude-3-7-sonnet hoặc gemini-2.5-flash"
              style={{ width: '100%', padding: '8px 10px', borderRadius: '6px', border: '1px solid var(--border-color)' }}
            />
          </div>

          <div style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
            <label style={{ display: 'block', fontSize: '0.84rem', fontWeight: 600, marginBottom: '4px' }}>Chỉ dẫn Hệ thống (Soul Prompt)</label>
            <textarea
              rows={8}
              value={soulMarkdown}
              onChange={(e) => setSoulMarkdown(e.target.value)}
              placeholder="Nhập tính cách, quy chuẩn làm việc và chuyên môn của Agent..."
              style={{ width: '100%', padding: '10px', borderRadius: '6px', border: '1px solid var(--border-color)', resize: 'vertical' }}
            />
          </div>

          <div style={{ marginTop: 'auto', display: 'flex', gap: '10px', justifyContent: 'flex-end', paddingTop: '10px' }}>
            <button
              type="button"
              onClick={onClose}
              style={{ padding: '8px 16px', borderRadius: '6px', border: '1px solid var(--border-color)', background: 'transparent', cursor: 'pointer' }}
            >
              Hủy
            </button>
            <button
              type="submit"
              disabled={loading}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '8px 18px',
                borderRadius: '6px',
                border: 'none',
                background: 'var(--accent-color, #2563eb)',
                color: '#fff',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              <Save size={16} />
              <span>{loading ? 'Đang lưu...' : 'Lưu Tác nhân'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
```

Create `web/src/components/workforce/WorkforceStudio.tsx`:
```tsx
'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { AgentEntity, CreateAgentPayload } from '@/lib/workforce-types';
import { 
  fetchWorkforceAgents, 
  activateWorkforceAgent, 
  createWorkforceAgent, 
  deleteWorkforceAgent 
} from '@/utils/workforce-api';
import AgentCard from './AgentCard';
import AgentDrawer from './AgentDrawer';
import OrgChartCanvas from '@/components/agents/OrgChartCanvas';
import { Plus, LayoutGrid, GitFork, Search, Sparkles } from 'lucide-react';

interface WorkforceStudioProps {
  onActivateProfile?: (name: string) => void;
  onNavigateToChat?: () => void;
  isSidebarCollapsed?: boolean;
}

export default function WorkforceStudio({ onActivateProfile, onNavigateToChat }: WorkforceStudioProps) {
  const [agents, setAgents] = useState<AgentEntity[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeView, setActiveView] = useState<'grid' | 'org'>('grid');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedDept, setSelectedDept] = useState<string>('all');
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  const [editingAgent, setEditingAgent] = useState<AgentEntity | null>(null);

  const loadAgents = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchWorkforceAgents();
      setAgents(data);
    } catch (err) {
      console.error('Failed to load workforce agents:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAgents();
  }, [loadAgents]);

  const handleActivate = async (agent: AgentEntity) => {
    await activateWorkforceAgent(agent.id);
    if (onActivateProfile) onActivateProfile(agent.name);
    loadAgents();
    if (onNavigateToChat) onNavigateToChat();
  };

  const handleCreate = async (payload: CreateAgentPayload) => {
    await createWorkforceAgent(payload);
    loadAgents();
  };

  const handleDelete = async (agent: AgentEntity) => {
    if (window.confirm(`Bạn có chắc chắn muốn xóa Agent '${agent.name}'?`)) {
      await deleteWorkforceAgent(agent.id);
      loadAgents();
    }
  };

  const filteredAgents = agents.filter(a => {
    const matchesSearch = a.name.toLowerCase().includes(searchQuery.toLowerCase()) || 
                          a.role_title.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesDept = selectedDept === 'all' || a.department === selectedDept;
    return matchesSearch && matchesDept;
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* Studio Header Bar */}
      <div style={{
        padding: '16px 24px',
        borderBottom: '1px solid var(--border-color)',
        background: 'var(--panel-bg, #ffffff)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexShrink: 0
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <h2 style={{ margin: 0, fontSize: '1.25rem', fontWeight: 700 }}>Đội ngũ Tác nhân (Workforce Studio)</h2>
          <span style={{ fontSize: '0.8rem', background: 'rgba(9, 105, 218, 0.08)', color: 'var(--accent-color)', padding: '2px 8px', borderRadius: '12px', fontWeight: 600 }}>
            {agents.length} tác nhân
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{ display: 'flex', background: 'var(--hover-bg, #f3f4f6)', borderRadius: '8px', padding: '2px' }}>
            <button
              onClick={() => setActiveView('grid')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 12px',
                borderRadius: '6px',
                border: 'none',
                background: activeView === 'grid' ? 'var(--panel-bg, #ffffff)' : 'transparent',
                fontWeight: activeView === 'grid' ? 600 : 500,
                cursor: 'pointer',
                boxShadow: activeView === 'grid' ? '0 1px 3px rgba(0,0,0,0.08)' : 'none'
              }}
            >
              <LayoutGrid size={15} />
              <span>Dạng Thẻ</span>
            </button>
            <button
              onClick={() => setActiveView('org')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 12px',
                borderRadius: '6px',
                border: 'none',
                background: activeView === 'org' ? 'var(--panel-bg, #ffffff)' : 'transparent',
                fontWeight: activeView === 'org' ? 600 : 500,
                cursor: 'pointer',
                boxShadow: activeView === 'org' ? '0 1px 3px rgba(0,0,0,0.08)' : 'none'
              }}
            >
              <GitFork size={15} />
              <span>Sơ đồ Tổ chức</span>
            </button>
          </div>

          <button
            onClick={() => { setEditingAgent(null); setIsDrawerOpen(true); }}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              borderRadius: '8px',
              border: 'none',
              background: 'var(--accent-color, #2563eb)',
              color: '#fff',
              fontWeight: 600,
              fontSize: '0.88rem',
              cursor: 'pointer'
            }}
          >
            <Plus size={16} />
            <span>Thêm Tác nhân</span>
          </button>
        </div>
      </div>

      {/* Main View Area */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '20px 24px', background: 'var(--bg-color, #f9fafb)' }}>
        {activeView === 'grid' ? (
          <div>
            {/* Search and Filter toolbar */}
            <div style={{ display: 'flex', gap: '12px', marginBottom: '20px' }}>
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                background: 'var(--panel-bg, #ffffff)',
                border: '1px solid var(--border-color)',
                borderRadius: '8px',
                padding: '6px 12px',
                width: '300px'
              }}>
                <Search size={16} style={{ color: 'var(--text-secondary)' }} />
                <input
                  type="text"
                  placeholder="Tìm kiếm tác nhân..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  style={{ border: 'none', outline: 'none', width: '100%', fontSize: '0.88rem', background: 'transparent' }}
                />
              </div>

              <select
                value={selectedDept}
                onChange={(e) => setSelectedDept(e.target.value)}
                style={{
                  background: 'var(--panel-bg, #ffffff)',
                  border: '1px solid var(--border-color)',
                  borderRadius: '8px',
                  padding: '6px 12px',
                  fontSize: '0.88rem'
                }}
              >
                <option value="all">Tất cả phòng ban</option>
                <option value="Engineering">Kỹ thuật</option>
                <option value="Content">Nội dung</option>
                <option value="Research">Nghiên cứu</option>
                <option value="Leadership">Điều hành</option>
                <option value="Operations">Vận hành</option>
              </select>
            </div>

            {loading ? (
              <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-secondary)' }}>
                Đang tải dữ liệu tác nhân...
              </div>
            ) : filteredAgents.length === 0 ? (
              <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-secondary)' }}>
                Chưa có tác nhân nào phù hợp.
              </div>
            ) : (
              <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
                gap: '16px'
              }}>
                {filteredAgents.map(agent => (
                  <AgentCard
                    key={agent.id}
                    agent={agent}
                    onActivate={handleActivate}
                    onEdit={(a) => { setEditingAgent(a); setIsDrawerOpen(true); }}
                    onDelete={handleDelete}
                  />
                ))}
              </div>
            )}
          </div>
        ) : (
          <div style={{ height: '100%', minHeight: '600px', background: 'var(--panel-bg, #ffffff)', borderRadius: '12px', border: '1px solid var(--border-color)', overflow: 'hidden' }}>
            <OrgChartCanvas
              employees={agents as any}
              onSelectEmployee={(emp) => {
                const found = agents.find(a => a.id === emp.id);
                if (found) { setEditingAgent(found); setIsDrawerOpen(true); }
              }}
            />
          </div>
        )}
      </div>

      <AgentDrawer
        isOpen={isDrawerOpen}
        onClose={() => setIsDrawerOpen(false)}
        onSave={handleCreate}
        initialData={editingAgent}
      />
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `npm --prefix web run test web/tests/workforce_studio.test.ts`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add web/src/components/workforce/ web/tests/workforce_studio.test.ts
git commit -m "feat(web): add unified WorkforceStudio component"
```

---

### Task 4: Clean Sidebar Navigation in `page.tsx`

**Files:**
- Modify: `web/src/app/page.tsx`
- Modify: `web/tests/sidebar_navigation.test.ts`

**Interfaces:**
- Produces:
  - Cleaned `activeTab` states: `'console' | 'knowledge' | 'kanban' | 'workforce'`
  - 4 primary workspace items in sidebar:
    - `console`: Chat
    - `knowledge`: Tri thức & Tài liệu
    - `kanban`: Nhiệm vụ & Quy trình
    - `workforce`: Đội ngũ Tác nhân
  - Settings button at bottom opens `UnifiedSettingsModal`.
  - Content area displays `WorkforceStudio` for the `workforce` tab.

- [ ] **Step 1: Update the test in `web/tests/sidebar_navigation.test.ts`**

Update `web/tests/sidebar_navigation.test.ts`:
```typescript
import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Clean Sidebar Navigation in page.tsx', () => {
  const pagePath = path.resolve(__dirname, '../src/app/page.tsx');
  const pageContent = fs.readFileSync(pagePath, 'utf8');

  it('contains the 4 core workspace items', () => {
    expect(pageContent).toContain("id: 'console'");
    expect(pageContent).toContain("id: 'knowledge'");
    expect(pageContent).toContain("id: 'kanban'");
    expect(pageContent).toContain("id: 'workforce'");
  });

  it('renders WorkforceStudio component for workforce tab', () => {
    expect(pageContent).toContain('WorkforceStudio');
    expect(pageContent).toContain("activeTab === 'workforce'");
  });

  it('integrates UnifiedSettingsModal cleanly', () => {
    expect(pageContent).toContain('UnifiedSettingsModal');
    expect(pageContent).toContain('isSettingsOpen');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm --prefix web run test web/tests/sidebar_navigation.test.ts`
Expected: FAIL on `id: 'workforce'` or `WorkforceStudio`

- [ ] **Step 3: Modify `web/src/app/page.tsx`**

1. Import `WorkforceStudio`:
   ```typescript
   import WorkforceStudio from '@/components/workforce/WorkforceStudio';
   ```
2. Update `primaryWorkspaceItems`:
   ```typescript
   const primaryWorkspaceItems = [
     { id: 'console', label: 'Trò chuyện', icon: <MessageSquare size={18} /> },
     { id: 'knowledge', label: 'Tri thức & Tài liệu', icon: <BookOpen size={18} /> },
     { id: 'kanban', label: 'Nhiệm vụ & Quy trình', icon: <Columns size={18} /> },
     { id: 'workforce', label: 'Đội ngũ Tác nhân', icon: <Users size={18} /> },
   ];
   ```
3. In main content renderer, replace old `agents`, `employees`, `company` renderers:
   ```tsx
   {activeTab === 'workforce' && (
     <WorkforceStudio
       onActivateProfile={setActiveProfileName}
       onNavigateToChat={() => setActiveTab('console')}
       isSidebarCollapsed={isSidebarCollapsed}
     />
   )}
   ```
4. Map `activeTab === 'knowledge'` to `SpaceWorkspace` / `DocumentHub`.

- [ ] **Step 4: Run test to verify it passes**

Run: `npm --prefix web run test web/tests/sidebar_navigation.test.ts`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add web/src/app/page.tsx web/tests/sidebar_navigation.test.ts
git commit -m "feat(web): streamline sidebar navigation to 4 core pillars"
```

---

### Task 5: End-to-End Verification & Documentation Update

**Files:**
- Create: `tests/test_phase1_e2e.py`
- Modify: `docs/superpowers/specs/2026-10-12-phase-1-sidebar-and-unified-agent-workforce-design.md`

- [ ] **Step 1: Write E2E backend integration test**

Create `tests/test_phase1_e2e.py`:
```python
from fastapi.testclient import TestClient
from src.api.main import app

def test_phase1_full_cycle():
    client = TestClient(app)

    # 1. Fetch workforce list
    res = client.get("/api/v1/workforce/agents")
    assert res.status_code == 200
    agents = res.json()["agents"]
    assert len(agents) > 0

    # 2. Pick first agent and activate
    first_agent_id = agents[0]["id"]
    act_res = client.post(f"/api/v1/workforce/agents/{first_agent_id}/activate")
    assert act_res.status_code == 200
    assert act_res.json()["ok"] is True
```

- [ ] **Step 2: Run all backend and frontend tests**

Run:
```bash
./venv/bin/pytest tests/test_workforce_api.py tests/test_phase1_e2e.py -v
npm --prefix web run test
```
Expected: All tests pass (0 failures).

- [ ] **Step 3: Update spec document status**

Change header in `docs/superpowers/specs/2026-10-12-phase-1-sidebar-and-unified-agent-workforce-design.md`:
```markdown
> **Status:** Implemented & Verified in Phase 1
```

- [ ] **Step 4: Commit**

```bash
git add tests/test_phase1_e2e.py docs/superpowers/specs/2026-10-12-phase-1-sidebar-and-unified-agent-workforce-design.md
git commit -m "docs: complete Phase 1 implementation and verification"
```
