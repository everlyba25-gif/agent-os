import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Sidebar Navigation in page.tsx', () => {
  const pagePath = path.resolve(__dirname, '../src/app/page.tsx');
  const pageContent = fs.readFileSync(pagePath, 'utf8');

  it('does not contain colorful emojis in sidebar items', () => {
    // Check that sidebar items use Lucide SVG components instead of raw emoji characters
    expect(pageContent).not.toContain("icon: '📋'");
    expect(pageContent).not.toContain("icon: '⏰'");
    expect(pageContent).not.toContain("icon: '⚡'");
    expect(pageContent).not.toContain("icon: '🧠'");
    expect(pageContent).not.toContain("icon: '🗂️'");
    expect(pageContent).not.toContain("icon: '📊'");
    expect(pageContent).not.toContain("<span>🏢</span>");
  });

  it('imports and integrates UnifiedSettingsModal', () => {
    expect(pageContent).toContain('UnifiedSettingsModal');
    expect(pageContent).toContain('isSettingsOpen');
  });

  it('contains Home and streamlined core workspace items', () => {
    expect(pageContent).toContain('Home');
    expect(pageContent).toContain('Workflows');
  });

  it('houses WorkforceStudio in UnifiedSettingsModal settings rather than left primary workspace sidebar', () => {
    expect(pageContent).toContain('UnifiedSettingsModal');
    expect(pageContent).not.toMatch(/primaryWorkspaceItems\s*=\s*\[[\s\S]*?id:\s*'workforce'/);
  });
});

