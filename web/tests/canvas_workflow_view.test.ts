import { describe, it, expect } from 'vitest';
import {
  addWorkflowTab,
  closeWorkflowTab,
  WorkflowTab,
} from '../src/components/workspace/CanvasWorkflowView';

describe('CanvasWorkflowView Tab Manager', () => {
  it('thêm tab mới và tự động active tab đó', () => {
    const initialTabs: WorkflowTab[] = [{ id: 'wf-1', title: 'TTS Reader' }];
    const res = addWorkflowTab(initialTabs, { id: 'wf-2', title: 'Bug Hunter' });
    expect(res.tabs).toHaveLength(2);
    expect(res.activeId).toBe('wf-2');
  });

  it('không nhân đôi tab nếu đã tồn tại và chỉ active tab đó', () => {
    const initialTabs: WorkflowTab[] = [
      { id: 'wf-1', title: 'TTS Reader' },
      { id: 'wf-2', title: 'Bug Hunter' },
    ];
    const res = addWorkflowTab(initialTabs, { id: 'wf-1', title: 'TTS Reader' });
    expect(res.tabs).toHaveLength(2);
    expect(res.activeId).toBe('wf-1');
  });

  it('đóng tab đang active thì chuyển active sang tab kế tiếp', () => {
    const initialTabs: WorkflowTab[] = [
      { id: 'wf-1', title: 'TTS Reader' },
      { id: 'wf-2', title: 'Bug Hunter' },
    ];
    const res = closeWorkflowTab(initialTabs, 'wf-2', 'wf-2');
    expect(res.tabs).toHaveLength(1);
    expect(res.activeId).toBe('wf-1');
  });
});
