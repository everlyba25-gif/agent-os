/**
 * Shared types and pure graph algorithms for the visual workflow builder.
 * Extracted from Workflows.tsx to keep the component focused on interaction.
 */

export type WorkflowTaskStatus =
  | 'idle'
  | 'running'
  | 'done'
  | 'error'
  | 'skipped'
  | 'aborted';

export type NodeType = 'input' | 'agent' | 'tool' | 'router' | 'output';

export interface WorkflowTask {
  id: string;
  type?: NodeType;
  label: string;
  prompt: string;
  toolName?: string;
  condition?: string;
  x: number;
  y: number;
  assignee_id?: string;
}

export interface WorkflowEdge {
  from: string;
  to: string;
  label?: string;
}

// ─── Canvas Constants ───────────────────────────────────────────────────
export const CW = 1200;
export const CH = 800;
export const NODE_W = 180;
export const NODE_H = 70;
export const NODE_RX = 8;
export const PORT_R = 5;

// ─── Graph Algorithms ───────────────────────────────────────────────────
export function buildAdj(tasks: WorkflowTask[], edges: WorkflowEdge[]) {
  const adj = new Map<string, string[]>();
  const indeg = new Map<string, number>();
  for (const t of tasks) {
    adj.set(t.id, []);
    indeg.set(t.id, 0);
  }
  for (const e of edges) {
    adj.get(e.from)?.push(e.to);
    indeg.set(e.to, (indeg.get(e.to) ?? 0) + 1);
  }
  return { adj, indeg };
}

export function topoLayers(tasks: WorkflowTask[], edges: WorkflowEdge[]): string[][] {
  if (tasks.length === 0) return [];
  const { adj, indeg } = buildAdj(tasks, edges);
  const layers: string[][] = [];
  let frontier = tasks.filter((t) => (indeg.get(t.id) ?? 0) === 0).map((t) => t.id);
  const placed = new Set<string>();
  while (frontier.length > 0) {
    layers.push(frontier);
    frontier.forEach((id) => placed.add(id));
    const next: string[] = [];
    for (const id of frontier) {
      for (const succ of adj.get(id) ?? []) {
        const newDeg = (indeg.get(succ) ?? 1) - 1;
        indeg.set(succ, newDeg);
        if (newDeg === 0) next.push(succ);
      }
    }
    frontier = next;
  }
  const unplaced = tasks.filter((t) => !placed.has(t.id)).map((t) => t.id);
  if (unplaced.length > 0) layers.push(unplaced);
  return layers;
}

export function wouldCreateCycle(
  tasks: WorkflowTask[],
  edges: WorkflowEdge[],
  newFrom: string,
  newTo: string,
): boolean {
  const testEdges = [...edges, { from: newFrom, to: newTo }];
  const { adj } = buildAdj(tasks, testEdges);
  const color = new Map<string, number>();
  for (const t of tasks) color.set(t.id, 0);

  function dfs(id: string): boolean {
    color.set(id, 1);
    for (const next of adj.get(id) ?? []) {
      const c = color.get(next) ?? 0;
      if (c === 1) return true;
      if (c === 0 && dfs(next)) return true;
    }
    color.set(id, 2);
    return false;
  }
  for (const t of tasks) {
    if ((color.get(t.id) ?? 0) === 0 && dfs(t.id)) return true;
  }
  return false;
}

export function computeAutoLayout(
  tasks: WorkflowTask[],
  edges: WorkflowEdge[],
): Record<string, { x: number; y: number }> {
  const layers = topoLayers(tasks, edges);
  const COL_W = 240;
  const ROW_H = 120;
  const MARGIN_X = 80;
  const MARGIN_Y = 100;
  const positions: Record<string, { x: number; y: number }> = {};
  for (let col = 0; col < layers.length; col++) {
    const layer = layers[col];
    const totalH = layer.length * ROW_H;
    const startY = Math.max(MARGIN_Y, (CH - totalH) / 2);
    for (let row = 0; row < layer.length; row++) {
      positions[layer[row]] = { x: MARGIN_X + col * COL_W, y: startY + row * ROW_H };
    }
  }
  return positions;
}

export function nextGridPos(count: number): { x: number; y: number } {
  const COLS = 4;
  const COL_W = 240;
  const ROW_H = 120;
  const col = count % COLS;
  const row = Math.floor(count / COLS);
  return { x: 80 + col * COL_W, y: 100 + row * ROW_H };
}
