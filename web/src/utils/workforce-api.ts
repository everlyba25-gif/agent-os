import { getApiUrl } from './api';
import { AgentEntity, CreateAgentPayload, UpdateAgentPayload } from '../lib/workforce-types';

let _cachedAgents: AgentEntity[] | null = null;
let _fetchPromise: Promise<AgentEntity[]> | null = null;

export function getCachedWorkforceAgents(): AgentEntity[] | null {
  return _cachedAgents;
}

export function clearWorkforceCache(): void {
  _cachedAgents = null;
  _fetchPromise = null;
}

export async function fetchWorkforceAgents(forceRefresh = false): Promise<AgentEntity[]> {
  if (forceRefresh) {
    _cachedAgents = null;
    _fetchPromise = null;
  } else if (_cachedAgents && _cachedAgents.length > 0) {
    return _cachedAgents;
  }

  if (_fetchPromise && !forceRefresh) {
    return _fetchPromise;
  }

  const url = getApiUrl('/api/v1/workforce/agents');
  _fetchPromise = (async (): Promise<AgentEntity[]> => {
    try {
      const res = await fetch(url);
      if (!res.ok) {
        throw new Error(`Failed to fetch agents: ${res.statusText}`);
      }
      const data = await res.json();
      const list: AgentEntity[] = data.agents || [];
      _cachedAgents = list;
      return list;
    } finally {
      _fetchPromise = null;
    }
  })();

  return _fetchPromise;
}

export async function activateWorkforceAgent(agentId: string): Promise<boolean> {
  clearWorkforceCache();
  const url = getApiUrl(`/api/v1/workforce/agents/${encodeURIComponent(agentId)}/activate`);
  const res = await fetch(url, { method: 'POST' });
  if (!res.ok) {
    throw new Error(`Failed to activate agent: ${res.statusText}`);
  }
  const data = await res.json();
  return Boolean(data.ok);
}

export async function createWorkforceAgent(payload: CreateAgentPayload): Promise<AgentEntity> {
  clearWorkforceCache();
  const url = getApiUrl('/api/v1/workforce/agents');
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to create agent: ${res.statusText}`);
  }
  const data = await res.json();
  return data.agent;
}

export async function updateWorkforceAgent(agentId: string, payload: UpdateAgentPayload): Promise<AgentEntity> {
  clearWorkforceCache();
  const url = getApiUrl(`/api/v1/workforce/agents/${encodeURIComponent(agentId)}`);
  const res = await fetch(url, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to update agent: ${res.statusText}`);
  }
  const data = await res.json();
  return data.agent;
}

export async function toggleWorkforceAgentChat(agentId: string, enabled: boolean): Promise<boolean> {
  clearWorkforceCache();
  const url = getApiUrl(`/api/v1/workforce/agents/${encodeURIComponent(agentId)}/toggle-chat`);
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ enabled }),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to toggle chat: ${res.statusText}`);
  }
  const data = await res.json();
  return Boolean(data.is_chat_enabled);
}

export async function deleteWorkforceAgent(agentId: string): Promise<boolean> {
  clearWorkforceCache();
  const url = getApiUrl(`/api/v1/workforce/agents/${encodeURIComponent(agentId)}`);
  const res = await fetch(url, { method: 'DELETE' });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to delete agent: ${res.statusText}`);
  }
  const data = await res.json();
  return Boolean(data.ok);
}
