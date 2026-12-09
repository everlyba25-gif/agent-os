import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Global CSS Theme Tokens for Gemini/Qwen Aesthetic', () => {
  const cssPath = path.resolve(__dirname, '../src/app/globals.css');
  const cssContent = fs.readFileSync(cssPath, 'utf8');

  it('defines refined sidebar and active/hover state variables in :root', () => {
    expect(cssContent).toContain('--sidebar-bg:');
    expect(cssContent).toContain('--hover-bg:');
    expect(cssContent).toContain('--active-bg:');
    expect(cssContent).toContain('--border-light:');
    expect(cssContent).toContain('--pill-shadow:');
  });

  it('defines dark theme overrides for new tokens', () => {
    expect(cssContent).toMatch(/\[data-theme=['"]dark['"]\][\s\S]*?--sidebar-bg:/);
    expect(cssContent).toMatch(/\[data-theme=['"]dark['"]\][\s\S]*?--active-bg:/);
  });

  it('defines styles for unified settings modal and floating capsule input', () => {
    expect(cssContent).toContain('.unified-settings-overlay');
    expect(cssContent).toContain('.unified-settings-dialog');
    expect(cssContent).toContain('.chat-input-capsule');
  });
});
