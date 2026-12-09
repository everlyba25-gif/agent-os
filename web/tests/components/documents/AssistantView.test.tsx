import { describe, it, expect } from 'vitest';
import AssistantView from '../../../src/components/documents/workspace/assistant/AssistantView';
import ProfileSelector from '../../../src/components/documents/workspace/assistant/ProfileSelector';
import fs from 'fs';
import path from 'path';

describe('AssistantView & ProfileSelector', () => {
  it('exports AssistantView and ProfileSelector', () => {
    expect(typeof AssistantView).toBe('function');
    expect(typeof ProfileSelector).toBe('function');
  });

  it('AssistantView includes message thread, thinking process, and prompt input box', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../../src/components/documents/workspace/assistant/AssistantView.tsx'), 'utf8');
    expect(content).toContain('data-testid="assistant-view"');
    expect(content).toContain('ProfileSelector');
    expect(content).toContain('onSendMessage');
    expect(content).toContain('Xem quá trình suy nghĩ của AI');
  });

  it('ProfileSelector renders profile dropdown menu', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../../src/components/documents/workspace/assistant/ProfileSelector.tsx'), 'utf8');
    expect(content).toContain('data-testid="profile-selector"');
    expect(content).toContain('onSelectProfile');
  });
});
