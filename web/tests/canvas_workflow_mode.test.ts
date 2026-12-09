import { describe, it, expect } from 'vitest';

export type CanvasMode = 'closed' | 'review' | 'document' | 'artifact' | 'workflow';

export interface CanvasState {
  mode: CanvasMode;
  workflowId?: string;
  isExpandedFullscreen: boolean;
  splitRatio: number;
}

export function openWorkflowReducer(state: CanvasState, workflowId: string, title?: string): CanvasState {
  return {
    ...state,
    mode: 'workflow',
    workflowId,
  };
}

export function toggleFullscreenReducer(state: CanvasState): CanvasState {
  return {
    ...state,
    isExpandedFullscreen: !state.isExpandedFullscreen,
  };
}

export function collapseCanvasReducer(state: CanvasState): CanvasState {
  return {
    ...state,
    mode: 'closed',
    isExpandedFullscreen: false,
  };
}

describe('Canvas Workflow Mode & Fullscreen Controls', () => {
  it('hỗ trợ mở mode workflow với id cụ thể', () => {
    const initial: CanvasState = { mode: 'closed', isExpandedFullscreen: false, splitRatio: 50 };
    const next = openWorkflowReducer(initial, 'tts-file-reader-workflow');
    expect(next.mode).toBe('workflow');
    expect(next.workflowId).toBe('tts-file-reader-workflow');
  });

  it('hỗ trợ toggle phóng to toàn màn hình (fullscreen)', () => {
    const initial: CanvasState = { mode: 'workflow', isExpandedFullscreen: false, splitRatio: 50 };
    const expanded = toggleFullscreenReducer(initial);
    expect(expanded.isExpandedFullscreen).toBe(true);
    const restored = toggleFullscreenReducer(expanded);
    expect(restored.isExpandedFullscreen).toBe(false);
  });

  it('hỗ trợ thu gọn canvas về trạng thái closed', () => {
    const initial: CanvasState = { mode: 'workflow', isExpandedFullscreen: true, splitRatio: 50 };
    const collapsed = collapseCanvasReducer(initial);
    expect(collapsed.mode).toBe('closed');
    expect(collapsed.isExpandedFullscreen).toBe(false);
  });
});
