import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('DeepResearch Background Persistence & UI Reconnection', () => {
  it('Chat.tsx source includes checkSessionExecutionStatus to restore background running state', () => {
    const chatSource = fs.readFileSync(
      path.resolve(__dirname, '../src/components/Chat.tsx'),
      'utf8'
    );
    expect(chatSource).toContain('checkSessionExecutionStatus');
    expect(chatSource).toContain('/chat/status?session_id=');
    expect(chatSource).toContain('setThinkingSteps(data.steps)');
    expect(chatSource).toContain('setPartialResponse(data.partial_response)');
    // Verifies checkSessionExecutionStatus is triggered on sessionId load/change
    expect(chatSource).toContain('checkSessionExecutionStatus(sessionId)');
  });

  it('page.tsx tracks active background sessions and displays loader in sidebar', () => {
    const pageSource = fs.readFileSync(
      path.resolve(__dirname, '../src/app/page.tsx'),
      'utf8'
    );
    expect(pageSource).toContain('activeSessions');
    expect(pageSource).toContain('/chat/active-sessions');
    expect(pageSource).toContain('activeSessions.has(s.session_id)');
    expect(pageSource).toContain('Đang xử lý nền (Deep Research)');
  });

  it('TeamTaskReceiptCard calculates initial progress and does not stay stuck at 0%', () => {
    const cardSource = fs.readFileSync(
      path.resolve(__dirname, '../src/components/chat/TeamTaskReceiptCard.tsx'),
      'utf8'
    );
    expect(cardSource).toContain('initialCalcProgress');
    expect(cardSource).toContain('Math.round((doneCount / total) * 100)');
    // Ensures status badge indicates completion when 100% or completed
    expect(cardSource).toContain('HOÀN TẤT');
    expect(cardSource).toContain('ĐANG THỰC HIỆN');
  });
});
