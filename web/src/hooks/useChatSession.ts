import { useCallback, useState } from 'react';
import { apiClient } from '../lib/api-client';

export function useChatSession(initialSessionId: string = 'default') {
  const [sessionId, setSessionId] = useState<string>(initialSessionId);
  const [isSending, setIsSending] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const sendMessage = useCallback(
    async (message: string, profile?: string) => {
      setIsSending(true);
      setError(null);
      try {
        return await apiClient.post('/chat', {
          message,
          session_id: sessionId,
          profile,
        });
      } catch (err) {
        const msg = err instanceof Error ? err.message : 'Failed to send chat message';
        setError(msg);
        throw err;
      } finally {
        setIsSending(false);
      }
    },
    [sessionId],
  );

  const cancelRun = useCallback(async () => {
    return apiClient.post('/chat/cancel', { session_id: sessionId });
  }, [sessionId]);

  const respondToPrompt = useCallback(
    async (response: string) => {
      return apiClient.post('/chat/respond', { session_id: sessionId, response });
    },
    [sessionId],
  );

  return {
    sessionId,
    setSessionId,
    isSending,
    error,
    sendMessage,
    cancelRun,
    respondToPrompt,
  };
}
