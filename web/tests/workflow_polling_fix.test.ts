import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';
import { isAllNodesFinished, TERMINAL_STATUSES } from '../src/components/Workflows';

describe('Workflow Polling Terminal Condition', () => {
  const tasks = [{ id: 'n1' }, { id: 'n2' }, { id: 'n3' }];

  it('không dừng polling khi một nhánh lỗi nhưng nhánh khác vẫn đang chạy', () => {
    const results = [
      { node_id: 'n1', status: 'error' },
      { node_id: 'n2', status: 'running' },
    ];
    expect(isAllNodesFinished(tasks, results)).toBe(false);
  });

  it('dừng polling khi toàn bộ tất cả node đều đã đạt terminal state', () => {
    const results = [
      { node_id: 'n1', status: 'error' },
      { node_id: 'n2', status: 'aborted' },
      { node_id: 'n3', status: 'done' },
    ];
    expect(isAllNodesFinished(tasks, results)).toBe(true);
  });

  it('TERMINAL_STATUSES bao gồm đầy đủ 4 trạng thái kết thúc: done, error, skipped, aborted', () => {
    expect(TERMINAL_STATUSES.has('done')).toBe(true);
    expect(TERMINAL_STATUSES.has('error')).toBe(true);
    expect(TERMINAL_STATUSES.has('skipped')).toBe(true);
    expect(TERMINAL_STATUSES.has('aborted')).toBe(true);
    expect(TERMINAL_STATUSES.has('running')).toBe(false);
    expect(TERMINAL_STATUSES.has('idle')).toBe(false);
  });

  it('Workflows.tsx không còn chứa race condition hasTerminalError', () => {
    const code = fs.readFileSync(
      path.resolve(__dirname, '../src/components/Workflows.tsx'),
      'utf8'
    );
    expect(code).not.toContain('hasTerminalError');
    expect(code).toContain('allNodesAccountedFor');
  });
});
