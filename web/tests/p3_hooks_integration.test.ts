import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { apiClient } from '../src/lib/api-client';

describe('P3 Frontend Hooks & Client Integration', () => {
  const originalFetch = globalThis.fetch;

  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    globalThis.fetch = originalFetch;
    vi.unstubAllGlobals();
  });

  it('dispatches agent-os:unauthorized event on 401 response', async () => {
    const dispatchSpy = vi.fn();
    vi.stubGlobal('window', {
      location: { hostname: 'localhost', protocol: 'http:' },
      localStorage: { getItem: () => null },
      dispatchEvent: dispatchSpy,
    });

    globalThis.fetch = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ detail: 'Authentication required' }), {
        status: 401,
        headers: { 'content-type': 'application/json' },
      }),
    ) as unknown as typeof fetch;

    await expect(apiClient.get('/api/sandbox/list')).rejects.toThrow(/401/);
    expect(dispatchSpy).toHaveBeenCalledTimes(1);
    const evt = dispatchSpy.mock.calls[0][0] as CustomEvent;
    expect(evt.type).toBe('agent-os:unauthorized');
  });

  it('extracts structured ApiResponse.fail error messages', async () => {
    globalThis.fetch = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          success: false,
          error: { code: 'INTERNAL_SERVICE_ERROR', message: 'Safe failure message' },
        }),
        { status: 500, headers: { 'content-type': 'application/json' } },
      ),
    ) as unknown as typeof fetch;

    await expect(apiClient.post('/crews', {})).rejects.toThrow(/Safe failure message/);
  });
});
