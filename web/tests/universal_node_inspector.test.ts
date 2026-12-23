import { describe, it, expect } from 'vitest';
import {
  extractVariablesFromPrompt,
  buildTaskUpdatePayload,
  AGENT_OS_TOOLS,
  DEFAULT_AGENT_PROFILES,
} from '../src/components/workflows/UniversalNodeInspector';

describe('Universal Node Inspector Logic', () => {
  it('tự động bóc tách các biến {{var*}} và {{var|default}} từ prompt', () => {
    const prompt = `Phân tích tệp {{input_file*}} và ngôn ngữ {{language|vi}} với giới hạn {{max_count|10}}.`;
    const vars = extractVariablesFromPrompt(prompt);
    expect(vars).toHaveLength(3);

    expect(vars[0].name).toBe('input_file');
    expect(vars[0].isRequired).toBe(true);
    expect(vars[0].type).toBe('file');

    expect(vars[1].name).toBe('language');
    expect(vars[1].defaultValue).toBe('vi');
    expect(vars[1].type).toBe('dropdown');

    expect(vars[2].name).toBe('max_count');
    expect(vars[2].defaultValue).toBe('10');
    expect(vars[2].type).toBe('number');
  });

  it('cập nhật thuộc tính timeout và retry policy bền vững cho node', () => {
    const baseTask = { id: 'n2', label: 'Security Check' };
    const updated = buildTaskUpdatePayload(baseTask, {
      maxRetries: 3,
      backoffFactor: 2.0,
      timeoutSeconds: 300,
    });

    expect(updated.retryPolicy.maxRetries).toBe(3);
    expect(updated.retryPolicy.backoffFactor).toBe(2.0);
    expect(updated.timeoutSeconds).toBe(300);
  });

  it('đồng bộ toolName và agentId vào payload cập nhật node', () => {
    const baseTask = { id: 'n1', label: 'Audio Generation' };
    const updated = buildTaskUpdatePayload(baseTask, {
      toolName: 'tts_synthesize, create_slideshow',
      agentId: 'emp_tech_lead',
    });

    expect(updated.toolName).toBe('tts_synthesize, create_slideshow');
    expect(updated.tool_name).toBe('tts_synthesize, create_slideshow');
    expect(updated.agentId).toBe('emp_tech_lead');
    expect(updated.assignee_id).toBe('emp_tech_lead');
  });

  it('cung cấp danh sách AGENT_OS_TOOLS và DEFAULT_AGENT_PROFILES', () => {
    expect(AGENT_OS_TOOLS.length).toBeGreaterThan(5);
    const toolIds = AGENT_OS_TOOLS.map((t) => t.id);
    expect(toolIds).toContain('read_file');
    expect(toolIds).toContain('tts_synthesize');
    expect(toolIds).toContain('web_search');
    expect(toolIds).toContain('image_generate');

    expect(DEFAULT_AGENT_PROFILES.length).toBeGreaterThan(5);
    const agentIds = DEFAULT_AGENT_PROFILES.map((a) => a.id);
    expect(agentIds).toContain('emp_tech_lead');
    expect(agentIds).toContain('emp_developer');
    expect(agentIds).toContain('emp_researcher');
  });

  it('đồng bộ cấu hình for_each mở rộng (items_source, items_mode, batch_size, item_max_retries, fail_fast, workspace_outputs)', () => {
    const baseTask = { id: 'n_batch', label: 'Parallel Map', type: 'for_each' };
    const updated = buildTaskUpdatePayload(baseTask, {
      items_source: 'glob:chunks/*.md',
      items_mode: 'glob',
      batch_size: 10,
      item_max_retries: 2,
      fail_fast: true,
      workspace_outputs: ['out/*.md', 'summary.json'],
    });

    expect(updated.items_source).toBe('glob:chunks/*.md');
    expect(updated.items_mode).toBe('glob');
    expect(updated.batch_size).toBe(10);
    expect(updated.item_max_retries).toBe(2);
    expect(updated.fail_fast).toBe(true);
    expect(updated.workspace_outputs).toEqual(['out/*.md', 'summary.json']);
  });
});
