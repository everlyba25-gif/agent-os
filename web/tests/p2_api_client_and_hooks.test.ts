import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { getApiProtocol, getWsProtocol, getApiUrl, getWsUrl } from '../src/utils/api';
import { apiClient, setAuthToken, clearAuthToken, getAuthToken } from '../src/lib/api-client';

describe('P2 API Client & HTTPS/WSS Support', () => {
  const originalEnv = process.env;
  const originalFetch = globalThis.fetch;

  beforeEach(() => {
    process.env = { ...originalEnv };
    clearAuthToken();
  });

  afterEach(() => {
    process.env = originalEnv;
    globalThis.fetch = originalFetch;
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it('supports https and wss when NEXT_PUBLIC_API_PROTOCOL=https', () => {
    process.env.NEXT_PUBLIC_API_PROTOCOL = 'https';
    process.env.NEXT_PUBLIC_API_HOST = 'agent.example.com';
    process.env.NEXT_PUBLIC_API_PORT = '443';

    expect(getApiProtocol()).toBe('https');
    expect(getWsProtocol()).toBe('wss');
    expect(getApiUrl('/api/v1/system/health')).toBe('https://agent.example.com:443/api/v1/system/health');
    expect(getWsUrl('/pty')).toBe('wss://agent.example.com:443/pty');
  });

  it('attaches Authorization Bearer header when token is stored and supports patch', async () => {
    const store: Record<string, string> = {};
    vi.stubGlobal('window', {
      location: { hostname: 'localhost', protocol: 'http:' },
      localStorage: {
        getItem: (k: string) => store[k] ?? null,
        setItem: (k: string, v: string) => {
          store[k] = v;
        },
        removeItem: (k: string) => {
          delete store[k];
        },
      },
      dispatchEvent: vi.fn(),
    });

    setAuthToken('jwt-test-token-123');
    expect(getAuthToken()).toBe('jwt-test-token-123');

    const mockFetch = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { 'content-type': 'application/json' },
      }),
    );
    globalThis.fetch = mockFetch as unknown as typeof fetch;

    const res = await apiClient.patch<{ ok: boolean }>('/crews/c1', { name: 'Updated' });
    expect(res.ok).toBe(true);
    expect(mockFetch).toHaveBeenCalledTimes(1);
    const [, init] = mockFetch.mock.calls[0];
    expect((init.headers as Record<string, string>)['Authorization']).toBe('Bearer jwt-test-token-123');
    expect((init.headers as Record<string, string>)['Content-Type']).toBe('application/json');
    expect(init.method).toBe('PATCH');
  });

  it('does not force Content-Type application/json for FormData uploads', async () => {
    const mockFetch = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ uploaded: true }), {
        status: 200,
        headers: { 'content-type': 'application/json' },
      }),
    );
    globalThis.fetch = mockFetch as unknown as typeof fetch;

    const fd = new FormData();
    fd.append('file', new Blob(['hello'], { type: 'text/plain' }), 'hello.txt');

    const res = await apiClient.upload<{ uploaded: boolean }>('/api/documents/upload', fd);
    expect(res.uploaded).toBe(true);
    const [, init] = mockFetch.mock.calls[0];
    expect((init.headers as Record<string, string>)['Content-Type']).toBeUndefined();
    expect(init.body).toBe(fd);
  });
});
