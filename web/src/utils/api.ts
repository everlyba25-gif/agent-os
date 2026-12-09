export const getApiHost = (): string => {
  const envHost = process.env.NEXT_PUBLIC_API_HOST;
  if (typeof window !== 'undefined') {
    if (window.location.hostname === 'localhost') {
      return '127.0.0.1';
    }
    if (!envHost || envHost === '127.0.0.1' || envHost === 'localhost') {
      return window.location.hostname;
    }
  }
  return (envHost === 'localhost' || !envHost) ? '127.0.0.1' : envHost;
};

export const getApiPort = (defaultPort: string = '8050'): string => {
  return process.env.NEXT_PUBLIC_API_PORT || defaultPort;
};

export const getApiProtocol = (): 'http' | 'https' => {
  const envProto = (process.env.NEXT_PUBLIC_API_PROTOCOL || '').trim().toLowerCase();
  if (envProto === 'https' || envProto === 'http') {
    return envProto;
  }
  if (typeof window !== 'undefined' && window.location?.protocol === 'https:') {
    return 'https';
  }
  return 'http';
};

export const getWsProtocol = (): 'ws' | 'wss' => {
  return getApiProtocol() === 'https' ? 'wss' : 'ws';
};

export const getApiUrl = (path: string = '', defaultPort: string = '8050'): string => {
  const host = getApiHost();
  const port = getApiPort(defaultPort);
  const proto = getApiProtocol();
  return `${proto}://${host}:${port}${path}`;
};

export const getWsUrl = (path: string = '', defaultPort: string = '8050'): string => {
  const host = getApiHost();
  const port = getApiPort(defaultPort);
  const proto = getWsProtocol();
  return `${proto}://${host}:${port}${path}`;
};
