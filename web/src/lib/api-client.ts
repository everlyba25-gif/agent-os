/**
 * Standardized API client for the Agent OS web workspace.
 *
 * Components should call these helpers instead of constructing `fetch` calls
 * directly. Centralizes base-URL resolution, JWT Bearer headers, FormData
 * uploads, and structured error handling.
 */

import { getApiUrl } from '../utils/api';

const AUTH_TOKEN_KEY = 'agent_os_token';

export function getAuthToken(): string | null {
  if (typeof window === 'undefined' || !window.localStorage) {
    return null;
  }
  try {
    return window.localStorage.getItem(AUTH_TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setAuthToken(token: string): void {
  if (typeof window !== 'undefined' && window.localStorage) {
    try {
      window.localStorage.setItem(AUTH_TOKEN_KEY, token);
    } catch {
      // ignore storage quota errors
    }
  }
}

export function clearAuthToken(): void {
  if (typeof window !== 'undefined' && window.localStorage) {
    try {
      window.localStorage.removeItem(AUTH_TOKEN_KEY);
    } catch {
      // ignore
    }
  }
}

export interface ApiClientOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  body?: unknown;
  headers?: Record<string, string>;
  signal?: AbortSignal;
}

async function request<T = unknown>(path: string, options: ApiClientOptions = {}): Promise<T> {
  const { method = 'GET', body, headers: extraHeaders, signal } = options;
  const headers: Record<string, string> = { ...(extraHeaders || {}) };
  let payload: BodyInit | undefined;

  const token = getAuthToken();
  if (token && !headers['Authorization']) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  if (body !== undefined) {
    if (typeof FormData !== 'undefined' && body instanceof FormData) {
      payload = body;
    } else {
      if (!headers['Content-Type']) {
        headers['Content-Type'] = 'application/json';
      }
      payload = JSON.stringify(body);
    }
  }

  const res = await fetch(getApiUrl(path), {
    method,
    headers,
    body: payload,
    signal,
  });

  if (!res.ok) {
    if (res.status === 401 && typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('agent-os:unauthorized', { detail: { path } }));
    }
    let detail = res.statusText;
    try {
      const data = await res.json();
      detail = data?.error?.message || data?.detail || detail;
    } catch {
      // ignore non-JSON error bodies
    }
    throw new Error(`API ${method} ${path} failed (${res.status}): ${detail}`);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return (await res.json()) as T;
  }
  return (await res.text()) as unknown as T;
}

export const apiClient = {
  get: <T = unknown>(path: string, signal?: AbortSignal) => request<T>(path, { method: 'GET', signal }),
  post: <T = unknown>(path: string, body?: unknown, signal?: AbortSignal) =>
    request<T>(path, { method: 'POST', body, signal }),
  put: <T = unknown>(path: string, body?: unknown, signal?: AbortSignal) =>
    request<T>(path, { method: 'PUT', body, signal }),
  patch: <T = unknown>(path: string, body?: unknown, signal?: AbortSignal) =>
    request<T>(path, { method: 'PATCH', body, signal }),
  del: <T = unknown>(path: string, body?: unknown, signal?: AbortSignal) =>
    request<T>(path, { method: 'DELETE', body, signal }),
  upload: <T = unknown>(path: string, formData: FormData, signal?: AbortSignal) =>
    request<T>(path, { method: 'POST', body: formData, signal }),
  stream: async (path: string, options: ApiClientOptions = {}): Promise<Response> => {
    const { method = 'POST', body, headers: extraHeaders, signal } = options;
    const headers: Record<string, string> = { ...(extraHeaders || {}) };
    const token = getAuthToken();
    if (token && !headers['Authorization']) {
      headers['Authorization'] = `Bearer ${token}`;
    }
    let payload: BodyInit | undefined;
    if (body !== undefined) {
      if (typeof FormData !== 'undefined' && body instanceof FormData) {
        payload = body;
      } else {
        if (!headers['Content-Type']) {
          headers['Content-Type'] = 'application/json';
        }
        payload = JSON.stringify(body);
      }
    }
    const res = await fetch(getApiUrl(path), { method, headers, body: payload, signal });
    if (res.status === 401 && typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('agent-os:unauthorized', { detail: { path } }));
    }
    return res;
  },
};
