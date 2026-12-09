import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Unified Settings Modal Component Structure', () => {
  const modalPath = path.resolve(__dirname, '../src/components/settings/UnifiedSettingsModal.tsx');
  const generalPath = path.resolve(__dirname, '../src/components/settings/SettingsGeneral.tsx');

  it('verifies SettingsGeneral component exists and handles email/systemd config', () => {
    expect(fs.existsSync(generalPath)).toBe(true);
    const generalContent = fs.readFileSync(generalPath, 'utf8');
    expect(generalContent).toContain('Cấu hình Email SMTP & IMAP');
    expect(generalContent).toContain('Systemd Auto-start Service');
    expect(generalContent).not.toMatch(/[📋⏰⚡🧠🧩🔐🔌💬]/); // No emoji icons
  });

  it('verifies UnifiedSettingsModal imports managers and handles all 9 tabs including agents', () => {
    expect(fs.existsSync(modalPath)).toBe(true);
    const modalContent = fs.readFileSync(modalPath, 'utf8');
    expect(modalContent).toContain('WorkforceStudio');
    expect(modalContent).toContain('Đội ngũ Tác nhân');
    expect(modalContent).toContain('ModelsManager');
    expect(modalContent).toContain('SkillsManager');
    expect(modalContent).toContain('McpManager');
    expect(modalContent).toContain('ChannelsManager');
    expect(modalContent).toContain('EnvManager');
    expect(modalContent).toContain('SystemMonitor');
    expect(modalContent).toContain('UserProfile');
    expect(modalContent).toContain('SettingsGeneral');
    expect(modalContent).not.toMatch(/[📋⏰⚡🧠🧩🔐🔌💬]/); // No emoji icons in tabs
  });
});
