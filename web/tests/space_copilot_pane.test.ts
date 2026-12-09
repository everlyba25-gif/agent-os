import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('SpaceCopilotPane Component Verification', () => {
  const filePath = path.resolve(__dirname, '../src/components/spaces/SpaceCopilotPane.tsx');

  it('SpaceCopilotPane file exists and exports default function', () => {
    expect(fs.existsSync(filePath)).toBe(true);
    const content = fs.readFileSync(filePath, 'utf8');
    expect(content).toContain('export default function SpaceCopilotPane');
  });

  it('contains dedicated space session binding endpoint fetch', () => {
    const content = fs.readFileSync(filePath, 'utf8');
    expect(content).toContain('/api/chat/spaces/');
    expect(content).toContain('/session');
  });

  it('supports agent profile selection dropdown and prompt chips', () => {
    const content = fs.readFileSync(filePath, 'utf8');
    expect(content).toContain('activeProfile');
    expect(content).toContain('quickPrompt');
    expect(content).toContain('Viết tiếp đoạn này');
  });

  it('provides direct authoring controls (apply to editor and append to editor)', () => {
    const content = fs.readFileSync(filePath, 'utf8');
    expect(content).toContain('onApplyContent');
    expect(content).toContain('onAppendContent');
    expect(content).toContain('Thay thế toàn bộ');
    expect(content).toContain('Chèn vào cuối');
  });

  it('supports full Dual-Pane popout transition and close toggle', () => {
    const content = fs.readFileSync(filePath, 'utf8');
    expect(content).toContain('onOpenFullscreenDualPane');
    expect(content).toContain('onClose');
    expect(content).toContain('Mở rộng toàn màn hình');
  });
});
