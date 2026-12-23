'use client';

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';

export type CanvasMode = 'closed' | 'review' | 'document' | 'artifact' | 'workflow' | 'warroom';

export interface CanvasPayload {
  reviewId?: string;
  spaceId?: string;
  pageId?: string;
  workflowId?: string;
  runId?: string;
  crewId?: string;
  goalId?: string;
  revision?: number;
  title: string;
  content: string;
  author?: string;
  notes?: string;
  status?: 'pending' | 'approved' | 'declined';
  artifactPath?: string;
  artifactType?: 'markdown' | 'image' | 'code' | 'json' | 'html';
}

export interface CanvasContextType {
  mode: CanvasMode;
  payload: CanvasPayload | null;
  splitRatio: number;
  isExpandedFullscreen: boolean;
  openReview: (reviewOrData: string | CanvasPayload) => void;
  openDocument: (spaceIdOrDocId: string, pageId?: string, title?: string, content?: string) => void;
  openArtifact: (path: string, type?: string, content?: string) => void;
  openWorkflow: (runId: string, crewId?: string) => void;
  openWarRoom: (goalId?: string) => void;
  closeCanvas: () => void;
  collapseCanvas: () => void;
  toggleFullscreen: () => void;
  setSplitRatio: (ratio: number) => void;
  updateCanvasContent: (newContent: string) => void;
}

export const CANVAS_STORAGE_KEY = 'agent_os_canvas_split_ratio';

export function clampSplitRatio(ratio: number): number {
  if (isNaN(ratio)) return 50;
  return Math.min(75, Math.max(30, Math.round(ratio)));
}

const CanvasContext = createContext<CanvasContextType | undefined>(undefined);

export function CanvasProvider({ children }: { children: React.ReactNode }) {
  const [mode, setMode] = useState<CanvasMode>('closed');
  const [payload, setPayload] = useState<CanvasPayload | null>(null);
  const [isExpandedFullscreen, setIsExpandedFullscreen] = useState<boolean>(false);
  const [splitRatio, setSplitRatioState] = useState<number>(() => {
    if (typeof window !== 'undefined') {
      const saved = localStorage.getItem(CANVAS_STORAGE_KEY);
      if (saved) {
        const parsed = parseInt(saved, 10);
        if (!isNaN(parsed) && parsed >= 30 && parsed <= 75) return parsed;
      }
    }
    return 50;
  });

  const setSplitRatio = useCallback((ratio: number) => {
    const clamped = clampSplitRatio(ratio);
    setSplitRatioState(clamped);
    if (typeof window !== 'undefined') {
      localStorage.setItem(CANVAS_STORAGE_KEY, clamped.toString());
    }
  }, []);

  const openReview = useCallback((dataOrId: string | CanvasPayload) => {
    if (typeof dataOrId === 'string') {
      setPayload({
        reviewId: dataOrId,
        title: `Bản Thẩm Định (${dataOrId})`,
        content: '',
        status: 'pending'
      });
    } else {
      setPayload(dataOrId);
    }
    setMode('review');
  }, []);

  const openDocument = useCallback((
    spaceIdOrDocId: string,
    pageId?: string,
    title = 'Tài liệu',
    content = ''
  ) => {
    const resolvedPageId = pageId || spaceIdOrDocId;
    const resolvedSpaceId = pageId ? spaceIdOrDocId : 'default';
    setPayload({
      spaceId: resolvedSpaceId,
      pageId: resolvedPageId,
      title: title || `Tài liệu: ${resolvedPageId}`,
      content
    });
    setMode('document');
  }, []);

  const openArtifact = useCallback((path: string, type = 'markdown', content = '') => {
    setPayload({ title: path.split('/').pop() || 'Artifact', content, artifactPath: path, artifactType: type as any });
    setMode('artifact');
  }, []);

  const openWorkflow = useCallback((runId: string, crewId?: string) => {
    setPayload({
      workflowId: runId,
      runId,
      crewId,
      title: crewId ? `Workflow: ${crewId}` : `Workflow: ${runId}`,
      content: ''
    });
    setMode('workflow');
  }, []);

  const openWarRoom = useCallback((goalId?: string) => {
    setPayload({
      goalId,
      title: goalId ? `Team War Room (${goalId})` : 'Team War Room',
      content: ''
    });
    setMode('warroom');
    if (typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('open-warroom', { detail: { goalId } }));
    }
  }, []);

  const closeCanvas = useCallback(() => {
    setMode('closed');
    setPayload(null);
    setIsExpandedFullscreen(false);
  }, []);

  const collapseCanvas = useCallback(() => {
    setMode('closed');
    setIsExpandedFullscreen(false);
  }, []);

  const toggleFullscreen = useCallback(() => {
    setIsExpandedFullscreen((prev) => !prev);
  }, []);

  const updateCanvasContent = useCallback((newContent: string) => {
    setPayload((prev) => prev ? { ...prev, content: newContent } : null);
  }, []);

  return (
    <CanvasContext.Provider
      value={{
        mode,
        payload,
        splitRatio,
        isExpandedFullscreen,
        openReview,
        openDocument,
        openArtifact,
        openWorkflow,
        openWarRoom,
        closeCanvas,
        collapseCanvas,
        toggleFullscreen,
        setSplitRatio,
        updateCanvasContent
      }}
    >
      {children}
    </CanvasContext.Provider>
  );
}

export function useCanvas(): CanvasContextType {
  const context = useContext(CanvasContext);
  if (!context) {
    throw new Error('useCanvas must be used within a CanvasProvider');
  }
  return context;
}
