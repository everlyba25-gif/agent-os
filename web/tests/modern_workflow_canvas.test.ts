import { describe, it, expect } from 'vitest';
import {
  convertTasksToReactFlowNodes as convertTasksFromCanvas,
  convertEdgesToReactFlowEdges as convertEdgesFromCanvas,
  layoutWithDagre,
} from '../src/components/workflows/ModernWorkflowCanvas';

export function convertTasksToReactFlowNodes(tasks: Array<{ id: string; label: string; type?: string; x: number; y: number }>) {
  return tasks.map((t) => ({
    id: t.id,
    type: t.type || 'agent',
    position: { x: t.x || 0, y: t.y || 0 },
    data: { label: t.label, rawTask: t },
  }));
}

export function convertEdgesToReactFlowEdges(edges: Array<{ from: string; to: string; label?: string }>) {
  return edges.map((e, idx) => ({
    id: `e-${e.from}-${e.to}-${idx}`,
    source: e.from,
    target: e.to,
    label: e.label || undefined,
    animated: true,
  }));
}

describe('Modern Workflow Canvas Data Adapters', () => {
  it('chuyển đổi danh sách WorkflowTask sang Node định dạng React Flow', () => {
    const tasks = [{ id: 'n1', label: 'Start Node', type: 'input', x: 100, y: 200 }];
    const nodes = convertTasksToReactFlowNodes(tasks);
    expect(nodes).toHaveLength(1);
    expect(nodes[0].id).toBe('n1');
    expect(nodes[0].position).toEqual({ x: 100, y: 200 });
    expect(nodes[0].data.label).toBe('Start Node');

    const realNodes = convertTasksFromCanvas(tasks);
    expect(realNodes).toHaveLength(1);
    expect(realNodes[0].id).toBe('n1');
    expect(realNodes[0].position).toEqual({ x: 100, y: 200 });
    expect(realNodes[0].data.label).toBe('Start Node');
  });

  it('chuyển đổi WorkflowEdge sang Edge React Flow có animated', () => {
    const edges = [{ from: 'n1', to: 'n2', label: 'YES' }];
    const rfEdges = convertEdgesToReactFlowEdges(edges);
    expect(rfEdges).toHaveLength(1);
    expect(rfEdges[0].source).toBe('n1');
    expect(rfEdges[0].target).toBe('n2');
    expect(rfEdges[0].label).toBe('YES');

    const realRfEdges = convertEdgesFromCanvas(edges);
    expect(realRfEdges).toHaveLength(1);
    expect(realRfEdges[0].source).toBe('n1');
    expect(realRfEdges[0].target).toBe('n2');
    expect(realRfEdges[0].label).toBe('YES');
    expect(realRfEdges[0].animated).toBe(true);
  });

  it('hỗ trợ tự động căn chỉnh Dagre layout', () => {
    const nodes = [
      { id: 'n1', position: { x: 0, y: 0 }, data: { label: 'Node 1' } },
      { id: 'n2', position: { x: 0, y: 0 }, data: { label: 'Node 2' } },
    ];
    const edges = [{ id: 'e1', source: 'n1', target: 'n2' }];
    const layouted = layoutWithDagre(nodes as any, edges as any, 'LR');
    expect(layouted).toHaveLength(2);
    expect(layouted[0].position.x).toBeLessThan(layouted[1].position.x);
  });
});
