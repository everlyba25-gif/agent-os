import type { WorkflowTaskStatus, WorkflowTask, WorkflowEdge, NodeType } from '../../lib/workflow-utils';

export type { WorkflowTaskStatus, WorkflowTask, WorkflowEdge, NodeType };

export interface WorkflowListItem {
  crew_id: string;
  name: string;
  description?: string;
  created_at: string;
  updated_at?: string;
  tasks?: string | WorkflowTask[];
  trigger_type?: 'manual' | 'schedule' | 'webhook';
  cron_expression?: string;
  schedule_kind?: 'cron' | 'interval' | 'once';
  schedule_interval_minutes?: number;
  schedule_status?: 'active' | 'paused';
  next_run_at?: string;
  last_run_at?: string;
  deliver_to?: string;
  delivery_target?: string;
}

export interface WorkflowRunItem {
  run_id: string;
  short_id: string;
  folder_name?: string;
  started_at?: string;
  completed_at?: string;
  status: string;
  total_nodes: number;
  done_count: number;
  error_count: number;
  has_audio: boolean;
  has_preview: boolean;
}

export const TERMINAL_STATUSES = new Set(['done', 'error', 'skipped', 'aborted']);

export function isAllNodesFinished(
  tasks: Array<{ id: string }>,
  results: Array<{ node_id: string; status: string }>
): boolean {
  if (tasks.length === 0) return true;
  return tasks.every((t) => {
    const r = results.find((res) => res.node_id === t.id);
    return r !== undefined && TERMINAL_STATUSES.has(r.status);
  });
}

const WORKFLOW_DATE_FMT = new Intl.DateTimeFormat('en-US', {
  month: 'short',
  day: 'numeric',
  year: 'numeric',
});

export function formatWorkflowCreatedDate(raw?: string): string {
  const s = (raw || '').trim();
  if (!s) return '—';
  const normalized = /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(s) ? s.replace(' ', 'T') + 'Z' : s;
  const parsed = new Date(normalized);
  if (Number.isNaN(parsed.getTime())) return s.slice(0, 10);
  return WORKFLOW_DATE_FMT.format(parsed);
}

export function getWorkflowStepCount(w: WorkflowListItem): number {
  if (Array.isArray(w.tasks)) return w.tasks.length;
  if (typeof w.tasks === 'string' && w.tasks.trim()) {
    try {
      const parsed = JSON.parse(w.tasks);
      if (Array.isArray(parsed)) return parsed.length;
    } catch {
      return 0;
    }
  }
  return 0;
}

export function formatRunLabel(run: WorkflowRunItem, index: number, total: number): string {
  const num = total - index;
  let timeStr = '';
  if (run.started_at) {
    try {
      const d = new Date(run.started_at);
      timeStr = !isNaN(d.getTime())
        ? d.toLocaleString('vi-VN', {
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
          })
        : run.started_at;
    } catch {
      timeStr = run.started_at;
    }
  } else {
    timeStr = run.short_id || 'Run';
  }
  const statusLabel =
    run.status === 'done'
      ? '✓ Thành công'
      : run.status === 'error'
        ? '✕ Lỗi'
        : run.status === 'aborted'
          ? '⊘ Hủy'
          : run.status;
  return `#${num} · ${timeStr} (${statusLabel})`;
}

export function getWorkflowIcon(id: string): string {
  const key = id.toLowerCase();
  if (key.includes('translate') || key.includes('book')) return '📖';
  if (key.includes('video') || key.includes('tts')) return '🎬';
  if (key.includes('email') || key.includes('gmail')) return '📧';
  if (key.includes('research')) return '🔬';
  if (key.includes('bug')) return '🐛';
  if (key.includes('review') && key.includes('code')) return '🔍';
  if (key.includes('blog') || key.includes('content')) return '📝';
  if (key.includes('briefing') || key.includes('news')) return '📰';
  if (key.includes('idea')) return '💡';
  if (key.includes('learning')) return '📚';
  if (key.includes('weekly') || key.includes('planner')) return '📊';
  return '🤖';
}

export function parseWorkflowSteps(rawSteps: unknown): any[] {
  try {
    const parsed = typeof rawSteps === 'string' ? JSON.parse(rawSteps || '[]') : (rawSteps || []);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export interface ForEachProgressInfo {
  total: number;
  done: number;
  error: number;
  running: number;
  pending: number;
  pct: number;
  label?: string;
}

export function parseForEachProgress(steps: unknown): ForEachProgressInfo | null {
  const list = Array.isArray(steps) ? steps : parseWorkflowSteps(steps);
  if (!list || list.length === 0) return null;

  const itemSteps = list.filter((s) => /^item_\d+/.test(String(s?.tool || '')));
  if (itemSteps.length > 0) {
    let done = 0;
    let error = 0;
    let running = 0;
    let pending = 0;
    for (const s of itemSteps) {
      const toolStr = String(s?.tool || '');
      const outStr = String(s?.output || '');
      if (toolStr.endsWith('· done') || toolStr.endsWith('· cache') || outStr.startsWith('✓') || outStr.startsWith('⏭')) {
        done += 1;
      } else if (toolStr.endsWith('· error') || outStr.startsWith('❌')) {
        error += 1;
      } else if (outStr.includes('Chờ xử lý')) {
        pending += 1;
      } else {
        running += 1;
      }
    }
    const total = itemSteps.length;
    const pct = total > 0 ? Math.min(100, Math.round(((done + error) / total) * 100)) : 0;
    return { total, done, error, running, pending, pct };
  }

  for (let i = list.length - 1; i >= 0; i -= 1) {
    const text = `${String(list[i]?.tool || '')} ${String(list[i]?.output || '')}`;
    const m = text.match(
      /(\d+)\s*\/\s*(\d+)\s*(?:chunks?|items?|mục|files?)\s*(?:\((\d+)%\))?|(\d+)\s*\/\s*(\d+)\s*\((\d+)%\)/i
    );
    if (m && text.includes('%')) {
      const done = parseInt(m[1] ?? m[4], 10);
      const total = parseInt(m[2] ?? m[5], 10);
      const pctRaw = m[3] ?? m[6];
      const pct = pctRaw ? parseInt(pctRaw, 10) : total > 0 ? Math.round((done / total) * 100) : 0;
      if (total > 0) {
        return {
          total,
          done,
          error: 0,
          running: Math.max(0, total - done),
          pending: 0,
          pct: Math.min(100, pct),
          label: String(list[i]?.tool || '').trim(),
        };
      }
    }
  }

  return null;
}

export interface RunVarSchemaItem {
  type?: string;
  label?: string;
  desc?: string;
  options?: string[];
}

export interface ExtractedWorkflowVars {
  varDefaults: Record<string, string>;
  varOptions: Record<string, string[]>;
  varSchema: Record<string, RunVarSchemaItem>;
  requiredVars: string[];
}

/**
 * Extracts user-configurable {{var}} placeholders and explicit task.variables schemas
 * across all workflow tasks while ignoring internal DAG runtime variables.
 */
export function extractWorkflowVariables(tasks: WorkflowTask[]): ExtractedWorkflowVars {
  const varDefaults: Record<string, string> = {};
  const varOptions: Record<string, string[]> = {};
  const varSchema: Record<string, RunVarSchemaItem> = {};
  const requiredVars = new Set<string>();
  const varRegex = /\{\{([^}]+)\}\}/g;

  tasks.forEach((t) => {
    const explicitVars = (t as any).variables;
    if (explicitVars && typeof explicitVars === 'object' && !Array.isArray(explicitVars)) {
      Object.entries(explicitVars).forEach(([vName, vCfg]: [string, any]) => {
        if (!vName || !vCfg || typeof vCfg !== 'object') return;
        varSchema[vName] = {
          type: vCfg.type,
          label: vCfg.label,
          desc: vCfg.description || vCfg.desc,
          options: Array.isArray(vCfg.options) ? vCfg.options.map(String) : undefined,
        };
        if (vCfg.required) requiredVars.add(vName);
        if (Array.isArray(vCfg.options) && vCfg.options.length > 0) {
          varOptions[vName] = vCfg.options.map(String);
        }
        if (vCfg.default !== undefined && varDefaults[vName] === undefined) {
          varDefaults[vName] = String(vCfg.default);
        } else if (varDefaults[vName] === undefined) {
          varDefaults[vName] = '';
        }
      });
    }

    const texts = [t.prompt || '', t.condition || ''];
    texts.forEach((text) => {
      let match;
      while ((match = varRegex.exec(text)) !== null) {
        const inner = match[1].trim();
        const parts = inner.split('|');
        let name = (parts[0] || '').trim();
        let def = parts.length > 1 ? parts[1].trim() : '';
        const optsRaw = parts.length > 2 ? parts.slice(2).join('|').trim() : '';

        let isRequired = false;
        if (name.endsWith('*')) {
          isRequired = true;
          name = name.slice(0, -1).trim();
        }

        if (def.startsWith('(') && def.endsWith(')')) {
          def = def.slice(1, -1).trim();
        }
        if (def === 'không có') {
          def = '';
        }

        if (name && optsRaw) {
          const parsedOpts = optsRaw.split(',').map((o) => o.trim()).filter(Boolean);
          if (parsedOpts.length > 0 && !varOptions[name]) {
            varOptions[name] = parsedOpts;
          }
        }

        const isSystemPlaceholder =
          !isRequired &&
          !def &&
          (name === 'date' || name === 'timestamp' || name === 'run_id' || name === 'job_id');
        const isInternalPlaceholder =
          isSystemPlaceholder ||
          name === 'item' ||
          name === 'item_index' ||
          name.startsWith('item.') ||
          name.startsWith('nodes.') ||
          name.startsWith('variables.') ||
          name.startsWith('vars.');

        if (name && !isInternalPlaceholder) {
          if (isRequired) requiredVars.add(name);
          if (varDefaults[name] === undefined || (def && !varDefaults[name])) {
            varDefaults[name] = def;
          }
        }
      }
    });
  });

  return {
    varDefaults,
    varOptions,
    varSchema,
    requiredVars: Array.from(requiredVars),
  };
}

export function mapNodeResultsArray(
  resultsArray: any[],
  baseState: Record<string, WorkflowTaskStatus> = {}
) {
  const runState: Record<string, WorkflowTaskStatus> = { ...baseState };
  const nodeResults: Record<string, string> = {};
  const nodeSteps: Record<string, any[]> = {};
  const nodeMeta: Record<string, { duration_ms?: number; node_type?: string }> = {};

  resultsArray.forEach((r: any) => {
    runState[r.node_id] = r.status as WorkflowTaskStatus;
    if (r.result) nodeResults[r.node_id] = r.result;
    nodeMeta[r.node_id] = { duration_ms: r.duration_ms, node_type: r.node_type };
    nodeSteps[r.node_id] = parseWorkflowSteps(r.steps);
  });

  return { runState, nodeResults, nodeSteps, nodeMeta };
}
