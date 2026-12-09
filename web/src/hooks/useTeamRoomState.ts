import { useCallback, useState } from 'react';
import { apiClient } from '../lib/api-client';

export interface CrewSummary {
  id: string;
  name: string;
  domain_type?: string;
  description?: string;
}

export interface CrewGoalSummary {
  id: string;
  crew_id: string;
  title: string;
  status: string;
  progress_percentage?: number;
}

export function useTeamRoomState(initialCrewId: string = 'crew_default') {
  const [crews, setCrews] = useState<CrewSummary[]>([]);
  const [activeCrewId, setActiveCrewId] = useState<string>(initialCrewId);
  const [goals, setGoals] = useState<CrewGoalSummary[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const loadCrews = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiClient.get<{ crews?: CrewSummary[] } | CrewSummary[]>('/crews', signal);
      const list = Array.isArray(data) ? data : data?.crews || [];
      setCrews(list);
      return list;
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to load crews';
      setError(msg);
      return [];
    } finally {
      setLoading(false);
    }
  }, []);

  const loadGoals = useCallback(async (crewId: string, signal?: AbortSignal) => {
    try {
      const data = await apiClient.get<{ goals?: CrewGoalSummary[] } | CrewGoalSummary[]>(
        `/crews/${encodeURIComponent(crewId)}/goals`,
        signal,
      );
      const list = Array.isArray(data) ? data : data?.goals || [];
      setGoals(list);
      return list;
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to load goals';
      setError(msg);
      return [];
    }
  }, []);

  const sendMessage = useCallback(async (crewId: string, content: string, goalId?: string) => {
    return apiClient.post(`/crews/${encodeURIComponent(crewId)}/messages`, {
      content,
      goal_id: goalId,
    });
  }, []);

  return {
    crews,
    activeCrewId,
    setActiveCrewId,
    goals,
    loading,
    error,
    loadCrews,
    loadGoals,
    sendMessage,
  };
}
