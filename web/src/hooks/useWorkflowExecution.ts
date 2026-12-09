import { useCallback, useState } from 'react';
import { apiClient } from '../lib/api-client';

export interface WorkflowRunState {
  runId: string | null;
  status: 'idle' | 'running' | 'done' | 'error' | 'aborted' | 'waiting_approval';
  error: string | null;
}

export function useWorkflowExecution() {
  const [runState, setRunState] = useState<WorkflowRunState>({
    runId: null,
    status: 'idle',
    error: null,
  });

  const runWorkflow = useCallback(async (workflowId: string, payload?: Record<string, unknown>) => {
    setRunState({ runId: null, status: 'running', error: null });
    try {
      const res = await apiClient.post<{ run_id?: string; status?: string }>(
        `/workflow/${encodeURIComponent(workflowId)}/run`,
        payload || {},
      );
      setRunState({
        runId: res?.run_id || null,
        status: 'running',
        error: null,
      });
      return res;
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Workflow execution failed';
      setRunState({ runId: null, status: 'error', error: msg });
      throw err;
    }
  }, []);

  const stopWorkflow = useCallback(async (workflowId: string) => {
    const res = await apiClient.post(`/workflow/${encodeURIComponent(workflowId)}/stop`, {});
    setRunState((prev) => ({ ...prev, status: 'aborted' }));
    return res;
  }, []);

  const resumeFromNode = useCallback(async (workflowId: string, nodeId: string, runId?: string) => {
    setRunState((prev) => ({ ...prev, status: 'running', error: null }));
    return apiClient.post(`/workflow/${encodeURIComponent(workflowId)}/resume`, {
      node_id: nodeId,
      run_id: runId,
    });
  }, []);

  return {
    runState,
    setRunState,
    runWorkflow,
    stopWorkflow,
    resumeFromNode,
  };
}
