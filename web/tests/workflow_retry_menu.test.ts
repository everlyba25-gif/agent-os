import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';
import {
  canRerunFromNode,
  getAncestorNodeIds,
  getDescendantNodeIds,
  type WorkflowEdge,
} from '../src/lib/workflow-utils';
import { parseForEachProgress } from '../src/components/workflows/workflowTypes';

describe('Workflow retry-from-node upstream validation', () => {
  const linearEdges: WorkflowEdge[] = [
    { from: 'n1', to: 'n2' },
    { from: 'n2', to: 'n3' },
    { from: 'n3', to: 'n4' },
  ];

  it('collects non-loop ancestors and descendants accurately', () => {
    const edgesWithLoop: WorkflowEdge[] = [
      ...linearEdges,
      { from: 'n3', to: 'n2', is_loop: true },
    ];
    expect(Array.from(getAncestorNodeIds('n3', edgesWithLoop)).sort()).toEqual(['n1', 'n2']);
    expect(Array.from(getDescendantNodeIds('n2', edgesWithLoop)).sort()).toEqual(['n3', 'n4']);
    expect(Array.from(getAncestorNodeIds('n1', edgesWithLoop))).toEqual([]);
  });

  it('allows rerun from any node when run completed successfully', () => {
    const runState = { n1: 'done', n2: 'done', n3: 'done', n4: 'done' } as const;
    expect(canRerunFromNode('n1', linearEdges, runState, false, 'run-1').allowed).toBe(true);
    expect(canRerunFromNode('n3', linearEdges, runState, false, 'run-1').allowed).toBe(true);
    expect(canRerunFromNode('n4', linearEdges, runState, false, 'run-1').allowed).toBe(true);
  });

  it('allows rerun from failed/stopped node when all upstream nodes succeeded, blocks downstream', () => {
    const runState = { n1: 'done', n2: 'done', n3: 'error', n4: 'aborted' } as const;
    expect(canRerunFromNode('n2', linearEdges, runState, false, 'run-1').allowed).toBe(true);
    expect(canRerunFromNode('n3', linearEdges, runState, false, 'run-1').allowed).toBe(true);

    const n4Check = canRerunFromNode('n4', linearEdges, runState, false, 'run-1');
    expect(n4Check.allowed).toBe(false);
    expect(n4Check.reason).toContain('lỗi hoặc đã dừng');
  });

  it('blocks rerun when upstream node is aborted or idle (stopped mid-run)', () => {
    const runState = { n1: 'done', n2: 'aborted', n3: 'idle', n4: 'idle' } as const;
    expect(canRerunFromNode('n2', linearEdges, runState, false, 'run-1').allowed).toBe(true);
    expect(canRerunFromNode('n3', linearEdges, runState, false, 'run-1').allowed).toBe(false);
  });

  it('handles diamond/parallel branches independently', () => {
    const branchEdges: WorkflowEdge[] = [
      { from: 'n1', to: 'n2' },
      { from: 'n1', to: 'n3' },
      { from: 'n2', to: 'n4' },
      { from: 'n3', to: 'n4' },
    ];
    const runState = { n1: 'done', n2: 'error', n3: 'done', n4: 'aborted' } as const;
    expect(canRerunFromNode('n2', branchEdges, runState, false, 'run-1').allowed).toBe(true);
    expect(canRerunFromNode('n3', branchEdges, runState, false, 'run-1').allowed).toBe(true);
    expect(canRerunFromNode('n4', branchEdges, runState, false, 'run-1').allowed).toBe(false);
  });

  it('blocks rerun while workflow is actively running or without selectedRunId', () => {
    const runState = { n1: 'done', n2: 'done' } as const;
    expect(canRerunFromNode('n2', linearEdges, runState, true, 'run-1').allowed).toBe(false);
    expect(canRerunFromNode('n2', linearEdges, runState, false, null).allowed).toBe(false);
  });
});

describe('WorkflowRunChatPanel & WorkflowNodeDetailModal UI contracts', () => {
  it('renders clickable node icon menu with "Chạy lại" and "Chi tiết" items', () => {
    const panelCode = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workflows/WorkflowRunChatPanel.tsx'),
      'utf8'
    );
    expect(panelCode).toContain('handleOpenNodeMenu');
    expect(panelCode).toContain('role="menu"');
    expect(panelCode).toContain('role="menuitem"');
    expect(panelCode).toContain('Chạy lại');
    expect(panelCode).toContain('Chi tiết');
    expect(panelCode).toContain('canRerunFromNode');
    expect(panelCode).toContain('WorkflowNodeDetailModal');
  });

  it('uses native <dialog> with closedby and overscroll-behavior in WorkflowNodeDetailModal', () => {
    const modalCode = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workflows/WorkflowNodeDetailModal.tsx'),
      'utf8'
    );
    expect(modalCode).toContain('<dialog');
    expect(modalCode).toContain('showModal()');
    expect(modalCode).toContain('overscroll-behavior: contain');
    expect(modalCode).toContain('Nội dung đã thực hiện');
  });

  it('wires handleRetryFromNode and edges in Workflows.tsx', () => {
    const workflowsCode = fs.readFileSync(
      path.resolve(__dirname, '../src/components/Workflows.tsx'),
      'utf8'
    );
    expect(workflowsCode).toContain('handleRetryFromNode');
    expect(workflowsCode).toContain('onRetryFromNode={handleRetryFromNode}');
    expect(workflowsCode).toContain('edges={edges}');
    expect(workflowsCode).toContain('Chạy lại từ đầu node');
    expect(workflowsCode).toContain('confirmAsync');
  });

  it('exposes parser options (auto Apple Vision OCR, mineru-cloud, gemini-ocr, vision-ocr, mineru) in RunVarsModal and translate-book.json', () => {
    const modalCode = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workflows/RunVarsModal.tsx'),
      'utf8'
    );
    expect(modalCode).toContain('mineru-cloud');
    expect(modalCode).toContain('gemini-ocr');
    expect(modalCode).toContain('vision-ocr');
    expect(modalCode).toContain('Apple Vision OCR');
    expect(modalCode).toContain('mineru');

    const wfJson = JSON.parse(
      fs.readFileSync(path.resolve(__dirname, '../../workflows/translate-book.json'), 'utf8')
    );
    const prepareTask = wfJson.tasks.find((t: any) => t.id === 'prepare-request');
    expect(prepareTask.prompt).toContain('auto,mineru-cloud,gemini-ocr,vision-ocr,mineru,marker,docling');
  });
});

describe('parseForEachProgress', () => {
  it('computes generalized progress from item_N steps across done, error, running, and pending', () => {
    const progress = parseForEachProgress([
      { tool: 'item_1 · done', input: 'c1.md', output: '✓ Hoàn tất' },
      { tool: 'item_2 · cache', input: 'c2.md', output: '⏭️ Dùng cache' },
      { tool: 'item_3 · error', input: 'c3.md', output: '❌ Lỗi: timeout' },
      { tool: 'item_4 · agent', input: 'c4.md', output: '⏳ AI đang xử lý...' },
      { tool: 'item_5', input: 'c5.md', output: '⏳ Chờ xử lý...' },
    ]);
    expect(progress).toEqual({
      total: 5,
      done: 2,
      error: 1,
      running: 1,
      pending: 1,
      pct: 60,
    });
  });

  it('parses legacy batch tracker step summaries like Translate Book', () => {
    const progress = parseForEachProgress([
      { tool: 'Batch 1/3 · 160/184 chunks (87%)', input: 'translating', output: '160/184 chunks' },
    ]);
    expect(progress).not.toBeNull();
    expect(progress?.done).toBe(160);
    expect(progress?.total).toBe(184);
    expect(progress?.pct).toBe(87);
  });

  it('returns null for ordinary non-percentage agent steps', () => {
    const progress = parseForEachProgress([
      { tool: 'run_skill', input: 'translate-book convert', output: 'Completed successfully' },
    ]);
    expect(progress).toBeNull();
  });
});
