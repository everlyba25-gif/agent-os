import { describe, it, expect, vi, beforeEach } from 'vitest';

describe('Agent Switching Session Selection Logic', () => {
  interface SessionItem {
    session_id: string;
    title: string;
    timestamp: string;
    is_pinned: boolean;
    space_id: string | null;
    message_count?: number;
  }

  // Pure function representing the decision logic implemented in page.tsx
  function selectSessionOnAgentSwitch(sessions: SessionItem[]): {
    action: 'select_existing' | 'create_new';
    selectedSessionId?: string;
  } {
    const pureChatSessions = sessions.filter(
      (s) => !s.space_id && !s.session_id?.startsWith('space_')
    );

    const sessionsWithHistory = pureChatSessions.filter(
      (s) => (s.message_count && s.message_count > 0) || (s.title && s.title !== 'Cuộc trò chuyện mới')
    );

    if (sessionsWithHistory.length > 0) {
      // Sort by timestamp DESC to pick the most recently saved item
      const sorted = [...sessionsWithHistory].sort((a, b) => {
        const tA = new Date(a.timestamp || 0).getTime();
        const tB = new Date(b.timestamp || 0).getTime();
        return tB - tA;
      });
      return {
        action: 'select_existing',
        selectedSessionId: sorted[0].session_id
      };
    }

    return {
      action: 'create_new'
    };
  }

  it('selects the most recently saved item when agent has chat history', () => {
    const bookWriterSessions: SessionItem[] = [
      {
        session_id: 'session_old',
        title: 'Máu và Cháo Hành',
        timestamp: '2026-10-15 13:14:12',
        is_pinned: true,
        space_id: null,
        message_count: 108
      },
      {
        session_id: 'session_latest',
        title: 'Sài Gòn đêm bụi',
        timestamp: '2026-11-19 08:01:14',
        is_pinned: false,
        space_id: null,
        message_count: 10
      },
      {
        session_id: 'session_mid',
        title: 'Mũi tên Sài Gòn',
        timestamp: '2026-11-17 10:39:54',
        is_pinned: false,
        space_id: null,
        message_count: 22
      }
    ];

    const result = selectSessionOnAgentSwitch(bookWriterSessions);
    expect(result.action).toBe('select_existing');
    // Even though session_old was pinned, session_latest is the most recently saved item
    expect(result.selectedSessionId).toBe('session_latest');
  });

  it('chooses new chat when target agent has no sessions at all', () => {
    const emptySessions: SessionItem[] = [];
    const result = selectSessionOnAgentSwitch(emptySessions);
    expect(result.action).toBe('create_new');
    expect(result.selectedSessionId).toBeUndefined();
  });

  it('chooses new chat when target agent only has an empty draft session without history', () => {
    const draftSessions: SessionItem[] = [
      {
        session_id: 'session_empty_draft',
        title: 'Cuộc trò chuyện mới',
        timestamp: '2026-11-20 09:00:00',
        is_pinned: false,
        space_id: null,
        message_count: 0
      }
    ];

    const result = selectSessionOnAgentSwitch(draftSessions);
    expect(result.action).toBe('create_new');
  });

  it('filters out space sessions and selects the latest pure chat session with history', () => {
    const mixedSessions: SessionItem[] = [
      {
        session_id: 'space_session_1',
        title: 'Space Document Note',
        timestamp: '2026-11-20 10:00:00',
        is_pinned: false,
        space_id: 'space_default',
        message_count: 5
      },
      {
        session_id: 'session_real_chat',
        title: 'Trao đổi về kiến trúc hệ thống',
        timestamp: '2026-11-19 15:00:00',
        is_pinned: false,
        space_id: null,
        message_count: 4
      }
    ];

    const result = selectSessionOnAgentSwitch(mixedSessions);
    expect(result.action).toBe('select_existing');
    expect(result.selectedSessionId).toBe('session_real_chat');
  });
});
