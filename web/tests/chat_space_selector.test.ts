import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Chat Decoupling and SaveToSpace Modal Verification', () => {
  const chatPath = path.resolve(__dirname, '../src/components/Chat.tsx');
  const messageItemPath = path.resolve(__dirname, '../src/components/chat/ChatMessageItem.tsx');
  const saveModalPath = path.resolve(__dirname, '../src/components/common/SaveToSpaceModal.tsx');
  const pagePath = path.resolve(__dirname, '../src/app/page.tsx');

  it('Chat.tsx no longer contains cluttered space-selector dropdown or selectedSpaceId binding', () => {
    const content = fs.readFileSync(chatPath, 'utf8');
    expect(content).not.toContain('data-testid="space-selector"');
    expect(content).not.toContain('selectedSpaceId');
    expect(content).not.toContain('Space - Không chọn');
  });

  it('Chat.tsx cleanly integrates SaveToSpaceModal and onSaveToSpace handler', () => {
    const content = fs.readFileSync(chatPath, 'utf8');
    expect(content).toContain('SaveToSpaceModal');
    expect(content).toContain('saveToSpaceModalOpen');
    expect(content).toContain('handleOpenSaveToSpace');
    expect(content).toContain('onSaveToSpace={handleOpenSaveToSpace}');
  });

  it('ChatMessageItem.tsx provides 1-click [Lưu vào Space] button for assistant messages', () => {
    const content = fs.readFileSync(messageItemPath, 'utf8');
    expect(content).toContain('onSaveToSpace');
    expect(content).toContain('Lưu vào Space');
    expect(content).toContain('FolderPlus');
  });

  it('SaveToSpaceModal.tsx component exists and provides Space selection and page creation', () => {
    expect(fs.existsSync(saveModalPath)).toBe(true);
    const content = fs.readFileSync(saveModalPath, 'utf8');
    expect(content).toContain('export default function SaveToSpaceModal');
    expect(content).toContain('/api/spaces');
    expect(content).toContain('open-space-page');
  });

  it('page.tsx preserves space_id in session list handling and routes open-space-page to spaces tab', () => {
    const content = fs.readFileSync(pagePath, 'utf8');
    expect(content).toContain('space_id');
    expect(content).toContain("setActiveTab('spaces')");
  });
});
