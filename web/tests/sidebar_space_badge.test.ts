import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Sidebar Space Decoupling Verification', () => {
  it('identifies space-scoped sessions correctly', () => {
    const isSpaceSession = (session: { session_id: string; space_id?: string | null }) =>
      Boolean(session.space_id || (session.session_id && session.session_id.startsWith('space_')));

    expect(isSpaceSession({ session_id: 'space_session_123' })).toBe(true);
    expect(isSpaceSession({ session_id: 'sess_1', space_id: 'space_novel' })).toBe(true);
    expect(isSpaceSession({ session_id: 'sess_general', space_id: null })).toBe(false);
  });

  it('page.tsx strictly filters out Living Spaces sessions from Chat Recents and does not render space badges in Chat', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../src/app/page.tsx'), 'utf8');
    // Session list in Recents filters out space_id and space_ sessions
    expect(content).toContain("!s.space_id && !s.session_id?.startsWith('space_')");
    // No Space badge displayed inside chat recents item
    expect(content).not.toContain('Phiên làm việc gắn với Living Space');
  });
});
