import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import { getApiHost, getApiPort, getApiUrl, getWsUrl } from '../src/utils/api';

describe('Frontend API & WebSocket URL utilities', () => {
  const originalEnv = process.env;

  beforeEach(() => {
    process.env = { ...originalEnv };
  });

  afterEach(() => {
    process.env = originalEnv;
  });

  it('getApiHost should return 127.0.0.1 in Node/SSR environment by default', () => {
    delete process.env.NEXT_PUBLIC_API_HOST;
    expect(getApiHost()).toBe('127.0.0.1');
  });

  it('getApiHost should return configured env host if specified', () => {
    process.env.NEXT_PUBLIC_API_HOST = 'api.production.internal';
    expect(getApiHost()).toBe('api.production.internal');
  });

  it('getApiPort should default to 8050 if unset', () => {
    delete process.env.NEXT_PUBLIC_API_PORT;
    expect(getApiPort()).toBe('8050');
    expect(getApiPort('9000')).toBe('9000');
  });

  it('getApiPort should return NEXT_PUBLIC_API_PORT when defined', () => {
    process.env.NEXT_PUBLIC_API_PORT = '8088';
    expect(getApiPort()).toBe('8088');
  });

  it('getApiUrl should format standard HTTP API endpoint correctly', () => {
    delete process.env.NEXT_PUBLIC_API_HOST;
    delete process.env.NEXT_PUBLIC_API_PORT;
    expect(getApiUrl('/api/chat')).toBe('http://127.0.0.1:8050/api/chat');
    expect(getApiUrl('')).toBe('http://127.0.0.1:8050');
  });

  it('getWsUrl should format standard WebSocket endpoint correctly', () => {
    delete process.env.NEXT_PUBLIC_API_HOST;
    delete process.env.NEXT_PUBLIC_API_PORT;
    expect(getWsUrl('/ws/terminal')).toBe('ws://127.0.0.1:8050/ws/terminal');
  });
});
