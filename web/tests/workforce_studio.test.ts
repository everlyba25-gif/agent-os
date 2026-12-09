import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('WorkforceStudio Component Files', () => {
  it('WorkforceStudio exports default component and supports chat toggle', () => {
    const studioPath = path.resolve(__dirname, '../src/components/workforce/WorkforceStudio.tsx');
    expect(fs.existsSync(studioPath)).toBe(true);
    const content = fs.readFileSync(studioPath, 'utf8');
    expect(content).toContain('export default function WorkforceStudio');
    expect(content).toContain('toggleWorkforceAgentChat');
    expect(content).toContain('activateWorkforceAgent');
    expect(content).toContain('updateWorkforceAgent');
  });

  it('AgentCard contains chatbot toggle, execution badges and activation button', () => {
    const cardPath = path.resolve(__dirname, '../src/components/workforce/AgentCard.tsx');
    expect(fs.existsSync(cardPath)).toBe(true);
    const content = fs.readFileSync(cardPath, 'utf8');
    expect(content).toContain('Chọn cho Chat');
    expect(content).toContain('Chatbot');
    expect(content).toContain('onToggleChat');
    expect(content).toContain('llm_timeout');
  });

  it('AgentDrawer provides execution & safety tab with timeout and auto_resume', () => {
    const drawerPath = path.resolve(__dirname, '../src/components/workforce/AgentDrawer.tsx');
    expect(fs.existsSync(drawerPath)).toBe(true);
    const content = fs.readFileSync(drawerPath, 'utf8');
    expect(content).toContain('Thực thi & An toàn');
    expect(content).toContain('llmTimeout');
    expect(content).toContain('autoResume');
    expect(content).toContain('maxAutoResumes');
    expect(content).toContain('isChatEnabled');
  });
});
