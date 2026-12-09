import { describe, it, expect } from 'vitest';
import { getTabId, CanvasTabConfig } from '../src/components/crews/AdaptiveWarRoomCanvas';
import fs from 'fs';
import path from 'path';

describe('AdaptiveWarRoomCanvas Tab Switching & Normalization', () => {
  it('correctly normalizes tab id from both id and tab_id fields', () => {
    const backendTab: CanvasTabConfig = {
      id: 'specs',
      label: 'Specs Kỹ thuật',
      widget_type: 'rich_doc',
      artifact_key: 'specs',
    };
    expect(getTabId(backendTab)).toBe('specs');

    const fallbackTab: CanvasTabConfig = {
      tab_id: 'diff',
      label: 'Code Diff',
      widget_type: 'code_diff',
      artifact_key: 'diff',
    };
    expect(getTabId(fallbackTab)).toBe('diff');
  });

  it('source code includes getTabId and supports redline widget type', () => {
    const file = path.resolve(__dirname, '../src/components/crews/AdaptiveWarRoomCanvas.tsx');
    const content = fs.readFileSync(file, 'utf8');

    expect(content).toContain('getTabId');
    expect(content).toContain('case "redline"');
  });

  it('renders Files mode with clean tab navigation', () => {
    const file = path.resolve(__dirname, '../src/components/crews/AdaptiveWarRoomCanvas.tsx');
    const content = fs.readFileSync(file, 'utf8');

    expect(content).toContain('Files (');
    expect(content).not.toContain('Tệp tin nhiệm vụ');
    expect(content).toContain('currentMode === "files"');
  });

  it('verifies EditCrewModal structure and integration in TeamRoom', () => {
    const editModalPath = path.resolve(__dirname, '../src/components/crews/EditCrewModal.tsx');
    expect(fs.existsSync(editModalPath)).toBe(true);

    const editModalContent = fs.readFileSync(editModalPath, 'utf8');
    expect(editModalContent).toContain('Chỉnh Sửa Đội Ngũ');
    expect(editModalContent).toContain('Biên chế Đội ngũ Bots');
    expect(editModalContent).toContain('+ Tạo Bot mới');
    expect(editModalContent).toContain('Senior Fullstack Developer');
    expect(editModalContent).toContain('QA & Security Reviewer');
    expect(editModalContent).toContain('Chọn các Bot chuyên môn tham gia đội ngũ');

    const teamRoomPath = path.resolve(__dirname, '../src/components/crews/TeamRoom.tsx');
    const teamRoomContent = fs.readFileSync(teamRoomPath, 'utf8');
    expect(teamRoomContent).toContain('EditCrewModal');
    expect(teamRoomContent).toContain('isEditCrewOpen');
    expect(teamRoomContent).not.toContain('CÁC NHÓM TỰ TRỊ');

    // Regression check: ensure React hooks imports and proper variable order
    expect(teamRoomContent).toMatch(/import React,\s*\{[^}]*useCallback[^}]*\}\s*from\s*['"]react['"]/);
    const activeCrewIdx = teamRoomContent.indexOf('const activeCrew =');
    const fetchCrewMembersIdx = teamRoomContent.indexOf('const fetchCrewMembers =');
    expect(activeCrewIdx).toBeGreaterThan(0);
    expect(fetchCrewMembersIdx).toBeGreaterThan(0);
    expect(activeCrewIdx).toBeLessThan(fetchCrewMembersIdx);
  });
});
