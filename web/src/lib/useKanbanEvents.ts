'use client';

import { useEffect, useRef, useState, useCallback } from 'react';
import { getApiUrl } from '../utils/api';

export interface KanbanRealtimeEvent {
  event_type: string;
  task_id?: number;
  project_id?: number;
  feature_id?: number;
  payload?: Record<string, any>;
  timestamp: number;
}

export function useKanbanEvents(
  onEvent?: (event: KanbanRealtimeEvent) => void,
  projectId?: number
) {
  const [isConnected, setIsConnected] = useState(false);
  const [lastEvent, setLastEvent] = useState<KanbanRealtimeEvent | null>(null);
  const eventSourceRef = useRef<EventSource | null>(null);
  const retryTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const retryCountRef = useRef(0);

  const connect = useCallback(() => {
    if (typeof window === 'undefined') return;

    try {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }

      const sseUrl = getApiUrl('/kanban/events');
      const es = new EventSource(sseUrl);
      eventSourceRef.current = es;

      es.onopen = () => {
        setIsConnected(true);
        retryCountRef.current = 0;
      };

      const handleIncomingMessage = (eventType: string, e: MessageEvent) => {
        try {
          const parsed = JSON.parse(e.data);
          const evt: KanbanRealtimeEvent = {
            event_type: eventType,
            task_id: parsed.task_id,
            project_id: parsed.project_id,
            feature_id: parsed.feature_id,
            payload: parsed.payload || {},
            timestamp: parsed.timestamp || Date.now(),
          };

          // Filter by project_id if specified
          if (projectId && evt.project_id && evt.project_id !== projectId) {
            return;
          }

          setLastEvent(evt);
          if (onEvent) {
            onEvent(evt);
          }
        } catch (err) {
          console.error('[useKanbanEvents] Error parsing event payload:', err);
        }
      };

      // Register specific event listeners matching TaskEventType
      ['connected', 'TASK_READY', 'TASK_STATUS_CHANGED', 'WORKFLOW_DISPATCH', 'GATE_CHECK_REQUESTED'].forEach((evtType) => {
        es.addEventListener(evtType, (e) => handleIncomingMessage(evtType, e as MessageEvent));
      });

      es.onerror = () => {
        setIsConnected(false);
        es.close();

        // Exponential backoff reconnect
        const delay = Math.min(1000 * Math.pow(2, retryCountRef.current), 30000);
        retryCountRef.current += 1;
        retryTimeoutRef.current = setTimeout(() => {
          connect();
        }, delay);
      };
    } catch (err) {
      console.error('[useKanbanEvents] Connection initialization failed:', err);
    }
  }, [onEvent, projectId]);

  useEffect(() => {
    connect();

    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }
      if (retryTimeoutRef.current) {
        clearTimeout(retryTimeoutRef.current);
      }
    };
  }, [connect]);

  return { isConnected, lastEvent };
}
