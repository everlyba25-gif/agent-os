import { describe, it, expect, vi, beforeEach } from 'vitest';
import {
  fetchWorkforceAgents,
  activateWorkforceAgent,
  createWorkforceAgent,
  updateWorkforceAgent,
  toggleWorkforceAgentChat,
  deleteWorkforceAgent,
} from '../src/utils/workforce-api';

describe('Workforce API client utils', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('fetchWorkforceAgents returns list of agents', async () => {
    const mockAgents = [
      { id: 'emp-1', name: 'Architect', role_title: 'Lead Architect', is_active: true, is_chat_enabled: true },
    ];
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ agents: mockAgents }),
    } as any);

    const result = await fetchWorkforceAgents();
    expect(global.fetch).toHaveBeenCalledWith('http://127.0.0.1:8050/api/v1/workforce/agents');
    expect(result).toEqual(mockAgents);
  });

  it('activateWorkforceAgent posts to activation endpoint', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ ok: true, active_profile: 'Architect' }),
    } as any);

    const result = await activateWorkforceAgent('emp-1');
    expect(global.fetch).toHaveBeenCalledWith(
      'http://127.0.0.1:8050/api/v1/workforce/agents/emp-1/activate',
      { method: 'POST' }
    );
    expect(result).toBe(true);
  });

  it('createWorkforceAgent sends payload and returns created agent', async () => {
    const payload = {
      name: 'DevOps',
      role_title: 'Platform Engineer',
      llm_timeout: 30,
      auto_resume: true,
      max_auto_resumes: 3,
      is_chat_enabled: true,
    };
    const created = { id: 'emp-devops', ...payload, is_active: false };
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ agent: created, ok: true }),
    } as any);

    const result = await createWorkforceAgent(payload);
    expect(global.fetch).toHaveBeenCalledWith(
      'http://127.0.0.1:8050/api/v1/workforce/agents',
      expect.objectContaining({
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
    );
    expect(result).toEqual(created);
  });

  it('updateWorkforceAgent sends put request with payload', async () => {
    const payload = {
      role_title: 'Senior DevOps',
      llm_timeout: 45,
      auto_resume: false,
    };
    const updated = { id: 'emp-devops', name: 'DevOps', ...payload };
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ agent: updated, ok: true }),
    } as any);

    const result = await updateWorkforceAgent('emp-devops', payload);
    expect(global.fetch).toHaveBeenCalledWith(
      'http://127.0.0.1:8050/api/v1/workforce/agents/emp-devops',
      expect.objectContaining({
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
    );
    expect(result).toEqual(updated);
  });

  it('toggleWorkforceAgentChat sends post toggle-chat request', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ is_chat_enabled: true, ok: true }),
    } as any);

    const result = await toggleWorkforceAgentChat('emp-devops', true);
    expect(global.fetch).toHaveBeenCalledWith(
      'http://127.0.0.1:8050/api/v1/workforce/agents/emp-devops/toggle-chat',
      expect.objectContaining({
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ enabled: true }),
      })
    );
    expect(result).toBe(true);
  });

  it('deleteWorkforceAgent sends delete request', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ ok: true }),
    } as any);

    const result = await deleteWorkforceAgent('emp-devops');
    expect(global.fetch).toHaveBeenCalledWith(
      'http://127.0.0.1:8050/api/v1/workforce/agents/emp-devops',
      { method: 'DELETE' }
    );
    expect(result).toBe(true);
  });

  it('handles error gracefully when response is not ok', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: false,
      statusText: 'Bad Request',
      json: async () => ({ detail: 'Tên Agent không hợp lệ.' }),
    } as any);

    await expect(createWorkforceAgent({ name: '!!!' })).rejects.toThrow('Tên Agent không hợp lệ.');
  });
});
