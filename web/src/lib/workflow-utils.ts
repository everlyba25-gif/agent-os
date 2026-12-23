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

export type NodeType =
  | 'input'
  | 'agent'
  | 'tool'
  | 'router'
  | 'for_each'
  | 'batch'
  | 'gate'
  | 'output';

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
  // Concurrency, Batching & Rate Limiting config (for for_each / batch nodes)
  items_source?: string | unknown[];
  items_mode?: 'auto' | 'glob' | 'json' | 'lines' | string;
  batch_size?: number;
  item_max_retries?: number;
  item_backoff_factor?: number;
  fail_fast?: boolean;
  workspace_outputs?: string | string[];
  concurrency_limit?: number;
  rate_limit_rpm?: number;
  rate_limit_tpm?: number;
  min_concurrency?: number;
}

export interface WorkflowEdge {
  from: string;
  to: string;
  label?: string;
  is_loop?: boolean;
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

function getEdgeEndpoints(edge: WorkflowEdge): { fromId: string; toId: string; isLoop: boolean } {
  const raw = edge as any;
  const fromId = String(raw.from_node || raw.from || '');
  const toId = String(raw.to_node || raw.to || '');
  const isLoop = Boolean(raw.is_loop === true || String(raw.is_loop || '').trim().toLowerCase() === 'true');
  return { fromId, toId, isLoop };
}

/**
 * Returns all non-loop upstream ancestor node IDs of `nodeId`.
 */
export function getAncestorNodeIds(nodeId: string, edges: WorkflowEdge[]): Set<string> {
  const incoming = new Map<string, string[]>();
  for (const edge of edges) {
    const { fromId, toId, isLoop } = getEdgeEndpoints(edge);
    if (isLoop || !fromId || !toId) continue;
    const list = incoming.get(toId);
    if (list) list.push(fromId);
    else incoming.set(toId, [fromId]);
  }

  const ancestors = new Set<string>();
  const visited = new Set<string>([nodeId]);
  const queue = [...(incoming.get(nodeId) ?? [])];
  while (queue.length > 0) {
    const curr = queue.shift()!;
    if (visited.has(curr)) continue;
    visited.add(curr);
    ancestors.add(curr);
    for (const parent of incoming.get(curr) ?? []) {
      if (!visited.has(parent)) queue.push(parent);
    }
  }
  return ancestors;
}

/**
 * Returns all non-loop downstream descendant node IDs of `nodeId`.
 */
export function getDescendantNodeIds(nodeId: string, edges: WorkflowEdge[]): Set<string> {
  const outgoing = new Map<string, string[]>();
  for (const edge of edges) {
    const { fromId, toId, isLoop } = getEdgeEndpoints(edge);
    if (isLoop || !fromId || !toId) continue;
    const list = outgoing.get(fromId);
    if (list) list.push(toId);
    else outgoing.set(fromId, [toId]);
  }

  const descendants = new Set<string>();
  const visited = new Set<string>([nodeId]);
  const queue = [...(outgoing.get(nodeId) ?? [])];
  while (queue.length > 0) {
    const curr = queue.shift()!;
    if (visited.has(curr)) continue;
    visited.add(curr);
    descendants.add(curr);
    for (const child of outgoing.get(curr) ?? []) {
      if (!visited.has(child)) queue.push(child);
    }
  }
  return descendants;
}

export interface RerunEligibility {
  allowed: boolean;
  reason?: string;
}

/**
 * Checks whether a workflow run can be retried/resumed starting from `nodeId`.
 * Requires the workflow not to be actively running, a valid run ID, and all upstream
 * non-loop ancestor nodes to have finished without errors (`done` or `skipped`).
 */
export function canRerunFromNode(
  nodeId: string,
  edges: WorkflowEdge[],
  runState: Record<string, WorkflowTaskStatus | string>,
  isRunning: boolean,
  selectedRunId: string | null,
): RerunEligibility {
  if (isRunning) {
    return { allowed: false, reason: 'Quy trình đang chạy' };
  }
  if (!selectedRunId) {
    return { allowed: false, reason: 'Chưa có phiên chạy nào để chạy lại' };
  }

  const ancestors = getAncestorNodeIds(nodeId, edges);
  for (const ancId of ancestors) {
    const st = runState[ancId] || 'idle';
    if (st === 'error' || st === 'aborted' || st === 'rejected') {
      return {
        allowed: false,
        reason: 'Không thể chạy lại vì có node phía trước bị lỗi hoặc đã dừng',
      };
    }
    if (st !== 'done' && st !== 'skipped') {
      return {
        allowed: false,
        reason: 'Không thể chạy lại vì có node phía trước chưa hoàn thành',
      };
    }
  }
  return { allowed: true };
}
